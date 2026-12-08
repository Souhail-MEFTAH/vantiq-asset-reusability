"""Re-verify the assets installed in a namespace, and optionally record the results in each asset.json.

For every asset folder with an asset.json (retired assets and the test fixture are skipped, as
tools/check_assets.py does), it:
  1. reads the platform build (Context.buildInfo) and flags a change since the last saved run;
  2. compares the installed version with asset.json and the catalog entry;
  3. runs the healthCheck of each visible service of the installed assembly;
  4. snapshots the compiled imports, script hash and modified time of every GenAI flow in the namespace,
     diffs them against the last saved run, and flags imports known to fail at run time (FINDINGS B24);
  5. with --suites, runs those assets' native release suites;
  6. prints a pass/fail table.

It is read-only on the server unless --suites is given: selects, Context.buildInfo and the healthCheck
procedures, and nothing else. It never installs, uninstalls, publishes, re-saves or recompiles anything (a
recompile breaks GenAI flows on test.vantiq.com, FINDINGS B24). The healthChecks are the assets' own: some
make one small model call (AI Foundation's sends a five-token prompt, and the assets that depend on it call
it), and the MCP tool policy's records its last check and keeps its scheduled tool check.

--harness PATH also checks that each asset's package compiles, procedure by procedure and service by service,
by calling the Vantiq harness's `vq.py health <workspace> <package> --json` (PATH is its vq.py). It reads
only, through the same .mcp.json connection, and the run fails if the harness reads another namespace.

--suites NAME... runs the native release suites (`com.vantiq.accel.<domain>.tests.*`) of those assets, one at
a time, and only while holding the namespace's install lock (.locks/test2-install for AssetReusability_Test2).
The suites of an asset that calls models (`callsModels` in asset.json) also need --allow-model-calls. Native
test reports don't count model calls, so the run says so rather than giving a number. The suites run as they
stand, without the set-up some assets' own release runners do first (Alert-to-Action's Hub testMode window,
the ITSM ticket actions' configurations and cleanup).

Nothing is written locally unless asked. --save keeps the run and its flow snapshot in
verification/<namespace>/ (runs/<stamp>.json, and latest.json, which the next run diffs against). --record
also saves, then writes a verification entry at the top of each asset.json whose version is the installed
one, in the schema's shape, and only when the file's JSON layout can be kept exactly.

Usage:
    python -I tools/reverify.py [--namespace NS] [--asset NAME ...] [--save] [--record] [--harness PATH]
                                [--suites NAME ...] [--allow-model-calls] [--results DIR]

NAME is an assembly name or its unique ending, for example Hub or itsm.TicketActions. Exit code 1 when any
asset fails or a requested suite doesn't run. The token is read from .mcp.json and is never printed.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True  # keep tools/ free of __pycache__
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_assets  # noqa: E402  (a sibling script, not an installed package)
from sync_project import Mcp, load_endpoint, target  # noqa: E402

WORKSPACE = check_assets.WORKSPACE
# The consumer namespace of the current target: tools/targets.json, chosen with ACCEL_TARGET (test unless set).
TARGET = target()
NAMESPACE = TARGET["consumer"]
RESULTS = WORKSPACE / "verification"
# Native test runs in these namespaces wait for the lock that parallel sessions take for installs.
LOCKS = {NAMESPACE: WORKSPACE / ".locks" / TARGET["lock"]}
EVALUATORS = "com.vantiq.accel.eval.Evaluators"
# Modules whose GenAI flows fail at run time on test.vantiq.com, with the finding that says so. Remove an
# entry once its finding is fixed.
KNOWN_BAD_IMPORTS = {"vantiq.template_helpers": "B24"}
FLOW_FIELDS = ("imports", "scriptSha256", "runtimeVersion", "version", "modifiedAt")
FLOW_PROPS = ["name", "serviceName", "imports", "script", "runtimeVersion", "ars_version", "ars_modifiedAt"]
VERSION_AT_END = re.compile(r"Version (\d+\.\d+\.\d+)\.\s*$")
IMPORT_LINE = re.compile(r"\s*(?:from\s+([\w.]+)\s+import\b|import\s+([\w.]+))")
VERIFICATION_SCHEMA = check_assets.SCHEMA["properties"]["verifications"]["items"]
SUITE_TIMEOUT, POLL_SECONDS, PAGE_SIZE, HARNESS_TIMEOUT = 20 * 60, 10, 500, 300
LOCK_REMOVE_TRIES, LOCK_REMOVE_PAUSE = 5, 2
COLUMNS = ("Asset", "Version", "healthCheck", "Compile", "GenAI flows", "Suites", "Last recorded", "Result")
CELLS = ("version", "healthCheck", "compile", "flows", "suites")  # the checks behind the columns, in order


class Server:
    """The runner's only way to the namespace: reads, Context.buildInfo and healthCheck procedures.

    With allow_test_runs it may also start native test runs (an insert into system.testreports). Any other
    call is refused before it is sent, so a slip in this file can't become a write. Errors never carry the
    token.
    """

    def __init__(self, client, namespace, secrets=(), allow_test_runs=False):
        self.client, self.namespace = client, namespace
        self.secrets = [s for s in secrets if s]
        self.allow_test_runs = allow_test_runs

    def _call(self, tool, arguments):
        try:
            return self.client.call(tool, arguments)
        except Exception as e:  # urllib and server errors alike, re-raised without the token
            raise RuntimeError(redact(str(e), self.secrets)) from None

    def select(self, resource, qual=None, props=None, namespace=None):
        """Every matching row, page by page. The first request names no page: system.projects refuses the
        option (com.accessg2.ag2rs.invalid.select.option)."""
        rows, page = [], 1
        while True:
            options = {"limit": PAGE_SIZE, "page": page} if page > 1 else {"limit": PAGE_SIZE}
            arguments = {"resource": resource, "namespace": namespace or self.namespace, "options": options}
            if qual:
                arguments["qual"] = qual
            if props:
                arguments["props"] = props
            out = self._call("select", arguments)
            rows += out.get("results", [])
            if not out.get("hasMore"):
                return rows
            page += 1

    def execute(self, procedure):
        if procedure != "Context.buildInfo" and not procedure.endswith(".healthCheck"):
            raise PermissionError(f"{procedure} isn't a read the runner may make")
        return self._call("execute", {"resourceId": procedure, "namespace": self.namespace, "parameters": {}})

    def start_suite(self, suite, first_test):
        if not self.allow_test_runs:
            raise PermissionError("native test runs need --suites")
        return self._call("insert", {"resource": "system.testreports", "namespace": self.namespace,
                                     "instance": {"name": first_test, "testSuiteName": suite}})


def redact(text, secrets):
    for secret in secrets:
        text = text.replace(secret, "<token>")
    return text


def clip(text, limit):
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def short(name):
    return name.removeprefix("com.vantiq.accel.")


def package_of(name):
    """'com.vantiq.accel.notify.Hub' -> 'com.vantiq.accel.notify.': the asset's own package."""
    return name.rsplit(".", 1)[0] + "."


# --- local assets -------------------------------------------------------------------------------------------

def load_assets():
    """([(folder, meta)], [(folder name, problem)]) for the assets to re-verify."""
    assets, problems = [], []
    for folder in sorted(WORKSPACE.glob("com.vantiq.accel.*")):
        path = folder / "asset.json"
        if not folder.is_dir() or folder.name in check_assets.FIXTURES or not path.exists():
            continue
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            problems.append((folder.name, f"asset.json isn't valid JSON: {e}"))
            continue
        if meta.get("stage") != "Retired":
            assets.append((folder, meta))
    return assets, problems


def resolve(wanted, names):
    """Maps each NAME to the one assembly name that equals it or ends with '.' + NAME."""
    found = []
    for want in wanted:
        hits = [n for n in names if n == want or n.endswith("." + want)]
        if len(hits) != 1:
            raise SystemExit(f"{want!r} matches {len(hits)} of the assets checked"
                             + (f": {', '.join(hits)}" if hits else ""))
        found.append(hits[0])
    return found


def last_recorded(meta, namespace):
    """'2026-11-15 11bf5b9 pass' for the newest verification in this namespace, or '-'."""
    mine = [v for v in meta.get("verifications", []) if v.get("namespace") == namespace]
    if not mine:
        return "-"
    v = mine[0]
    return f"{v['date']} {v['build'].split()[-1]} {v['result']}"


# --- reading the namespace -----------------------------------------------------------------------------------

def version_in(description):
    """The x.y.z of the 'Version x.y.z.' that ends a project or catalog description, or None."""
    m = VERSION_AT_END.search(description or "")
    return m.group(1) if m else None


def build_label(info):
    """'1.45.0-SNAPSHOT 11bf5b9': the form asset.json verifications use."""
    return f"{info.get('buildVersion') or '?'} {(info.get('buildCommit') or '?')[:7]}"


def flow_key(row):
    """'<service>:<flow>' for a GenAI procedure, the bare name for a component, as projects list them."""
    return f"{row['serviceName']}:{row['name']}" if row.get("serviceName") else row["name"]


def snapshot_flows(rows):
    return {flow_key(r): {"imports": list(r.get("imports") or []),
                          "scriptSha256": hashlib.sha256((r.get("script") or "").encode("utf-8")).hexdigest(),
                          "runtimeVersion": r.get("runtimeVersion"),
                          "version": r.get("ars_version"),
                          "modifiedAt": r.get("ars_modifiedAt")}
            for r in rows}


def read_namespace(server, catalog):
    """Everything the checks read, in a handful of selects."""
    projects = server.select("system.projects", {"isAssembly": True}, ["name", "options", "visibleResources"])
    entries = server.select("ArsCatalogEntry", {"type": "assembly"}, ["name", "description", "version"],
                            namespace=catalog)
    return {
        "build": server.execute("Context.buildInfo") or {},
        "projects": {p["name"]: p for p in projects},
        "catalog": {e["name"]: e for e in entries},
        "healthServices": {p.get("serviceName") for p in server.select("procedures", {"name": "healthCheck"},
                                                                       ["serviceName"])},
        "flows": snapshot_flows(server.select("system.genaiflows", props=FLOW_PROPS)),
        "suites": server.select("system.testsuites", props=["name", "tests", "ars_properties"]),
    }


def load_previous(folder):
    """The last saved run for this namespace, or None."""
    path = folder / "latest.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"warning: {path} isn't valid JSON, so there is no earlier run to compare with")
        return None


# --- checks ----------------------------------------------------------------------------------------------------

def check(status, summary, detail):
    """One check's outcome, with a summary for the table and a detail for the report.

    status: pass; fail; warn (reported, doesn't fail the asset); skip (asked for but not run, which fails
    the run); off (not asked for).
    """
    return {"status": status, "summary": summary, "detail": detail}


def check_build(label, previous):
    """(changed: True, False or None when there's no saved run, what to print)."""
    if previous is None:
        return None, "no saved run to compare with"
    old = previous["build"]["label"]
    if old == label:
        return False, f"unchanged since the run of {previous['time']}"
    return True, f"CHANGED from {old} since the run of {previous['time']}"


def check_version(declared, installed, catalog, namespace):
    if installed is None:
        return check("fail", f"{declared}, not installed", f"not installed in {namespace}")
    problems = []
    if installed != declared:
        problems.append(f"asset.json says {declared}, but {installed} is installed")
    if catalog is None:
        problems.append("there's no catalog entry")
    elif catalog != installed:
        problems.append(f"the catalog has {catalog}, but {installed} is installed")
    if not problems:
        return check("pass", declared, f"{declared} in asset.json, installed and in the catalog")
    return check("fail", f"json {declared} inst {installed} cat {catalog or '-'}", "; ".join(problems))


def health_procedures(project, services_with_health):
    """<service>.healthCheck for each visible service of the installed assembly that has one."""
    refs = [v.get("resourceReference", "") for v in project.get("visibleResources") or []]
    services = [ref.split("/")[2] for ref in refs if ref.startswith("/services/")]
    return [f"{s}.healthCheck" for s in services if s in services_with_health]


def health_verdict(result):
    """(healthy, what to report) for one healthCheck's return value."""
    if not isinstance(result, dict) or "healthy" not in result:
        return False, f"returned {clip(json.dumps(result), 200)}, with no healthy field"
    if result["healthy"] is True:
        return True, "healthy"
    issues = result.get("issues") or []
    return False, "unhealthy: " + ("; ".join(str(i) for i in issues[:3]) if issues else "no issues listed")


def check_health(server, procedures):
    if not procedures:
        return check("fail", "none", "no visible service of the installed assembly has a healthCheck")
    verdicts = []
    for fqn in procedures:
        try:
            verdicts.append((fqn, *health_verdict(server.execute(fqn))))
        except RuntimeError as e:
            verdicts.append((fqn, False, f"the call failed: {e}"))
    healthy = all(ok for _, ok, _ in verdicts)
    detail = "; ".join(f"{short(fqn)} {say}" if len(verdicts) > 1 else say for fqn, _, say in verdicts)
    return check("pass" if healthy else "fail", "healthy" if healthy else "UNHEALTHY", clip(detail, 500))


def harness_health(harness, package, run=subprocess.run):
    """The Vantiq harness's compile state of one package: the JSON document `vq.py health --json` prints."""
    done = run([sys.executable, "-I", "-B", str(harness), "health", str(WORKSPACE), package, "--json"],
               capture_output=True, text=True, encoding="utf-8", timeout=HARNESS_TIMEOUT)
    try:
        return json.loads(done.stdout)
    except json.JSONDecodeError:
        said = (done.stderr or done.stdout or "").strip()
        raise RuntimeError(f"it printed no JSON (exit {done.returncode}): {clip(said, 300)}") from None


def compile_messages(errors):
    """'procedure/X: message (line 32)' for the first error the harness lists for each resource."""
    lines = []
    for resource, found in errors.items():
        found = found if isinstance(found, list) else [found]
        first = found[0] if found else ""
        if isinstance(first, dict):
            line = ((first.get("location") or {}).get("startPosition") or {}).get("line")
            text = (first.get("error") or {}).get("message") or json.dumps(first)
            text += f" (line {line})" if line else ""
        else:
            text = str(first)
        lines.append(f"{resource}: {text}" + (f" (and {len(found) - 1} more)" if len(found) > 1 else ""))
    return lines


def check_compile(name, harness, namespace, secrets=(), run=subprocess.run):
    """Whether the asset's package compiles, from the Vantiq harness; off without --harness."""
    if harness is None:
        return check("off", "-", "not asked for")
    package = package_of(name)[:-1]
    try:
        doc = harness_health(harness, package, run)
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        return check("fail", "error", redact(f"vq.py health {package}: {clip(str(e), 300)}", secrets))
    if doc.get("namespace") != namespace:
        return check("fail", "error", f"vq.py health read {doc.get('namespace')}, not {namespace}")
    errors = doc.get("errors") or {}
    if doc.get("clean") and not errors:
        return check("pass", "clean", f"{package} compiles (vq.py health)")
    detail = f"{package} (vq.py health): " + "; ".join(compile_messages(errors))
    return check("fail", f"{len(errors)} errors", redact(clip(detail, 600), secrets))


def imported_modules(imports):
    return {m.group(1) or m.group(2) for m in map(IMPORT_LINE.match, imports) if m}


def known_bad(flow):
    """The findings whose broken modules this snapshotted flow imports."""
    return sorted({KNOWN_BAD_IMPORTS[m] for m in imported_modules(flow["imports"]) if m in KNOWN_BAD_IMPORTS})


def diff_flows(old, new):
    """Added and removed flows, and the changed fields of each flow in both snapshots."""
    changed = {k: [f for f in FLOW_FIELDS if old[k].get(f) != new[k].get(f)] for k in sorted(old.keys() & new.keys())}
    return {"added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
            "changed": {k: fields for k, fields in changed.items() if fields}}


def check_flows(name, snapshot, diff, since):
    """The asset's GenAI flows (those in its package): changes since the last run, and known-bad imports."""
    prefix = package_of(name)
    keys = sorted(k for k in snapshot if k.startswith(prefix))
    moved = {}
    if diff is not None:
        moved.update({k: ["added"] for k in diff["added"]})
        moved.update({k: ["removed"] for k in diff["removed"]})
        moved.update(diff["changed"])
        moved = {k: fields for k, fields in moved.items() if k.startswith(prefix)}
    if not keys and not moved:
        return check("pass", "-", "none")
    bad = {k: findings for k in keys if (findings := known_bad(snapshot[k]))}
    if diff is None:
        summary, detail = f"{len(keys)} (first)", f"{len(keys)} flows, first snapshot"
    elif moved:
        summary = f"{len(keys)}, {len(moved)} changed"
        detail = f"{len(keys)} flows, changed since {since}: " + ", ".join(
            f"{short(k)} ({' '.join(f)})" for k, f in sorted(moved.items()))
    else:
        summary, detail = f"{len(keys)} same", f"{len(keys)} flows, unchanged since {since}"
    for finding in sorted({f for fs in bad.values() for f in fs}):
        hit = [k for k, fs in bad.items() if finding in fs]
        modules = sorted(m for m, f in KNOWN_BAD_IMPORTS.items() if f == finding)
        summary += f", {len(hit)} {finding}"
        detail += f"; {len(hit)} import {' or '.join(modules)} ({finding}): " + ", ".join(short(k) for k in hit)
    return check("warn" if moved or bad else "pass", summary, clip(detail, 600))


def verify_asset(server, meta, state, diff, since, namespace):
    """The version, healthCheck and GenAI-flow checks for one asset."""
    name = meta["name"]
    project = state["projects"].get(name)
    entry = state["catalog"].get(name) or {}
    installed = version_in(((project or {}).get("options") or {}).get("description"))
    checks = {"version": check_version(meta["version"], installed, version_in(entry.get("description")), namespace)}
    if project is None:
        checks["healthCheck"] = check("fail", "-", "not run: the assembly isn't installed")
    else:
        checks["healthCheck"] = check_health(server, health_procedures(project, state["healthServices"]))
    checks["flows"] = check_flows(name, state["flows"], diff, since)
    return {"name": name, "declared": meta["version"], "installed": installed,
            "catalogRevision": entry.get("version"), "callsModels": meta["callsModels"],
            "lastRecorded": last_recorded(meta, namespace), "checks": checks}


def asset_result(result):
    """pass when the version, healthCheck and any suites that ran passed; GenAI-flow warnings don't fail."""
    statuses = [c["status"] for c in result["checks"].values()]
    return "FAIL" if "fail" in statuses else "pass"


# --- native release suites -------------------------------------------------------------------------------------

def release_suites(name, suite_rows):
    """The asset's native release suites: com.vantiq.accel.<domain>.tests.*, with tests, and generated
    neither by Vantiq (the empty per-resource unit suites) nor by the AI evaluators, whose suites share the
    evaluators' own com.vantiq.accel.eval.tests package."""
    prefix = package_of(name) + "tests."
    return [s for s in suite_rows if s["name"].startswith(prefix) and s.get("tests")
            and not (s.get("ars_properties") or {}).get("isGenerated")
            and (s.get("ars_properties") or {}).get("generatedBy") != EVALUATORS]


def evaluation_suites(name, suite_rows):
    """Suites the AI evaluators generated for the asset. Not run here: they are AI evaluations, scored with
    Evaluators.scorecard against the thresholds in the asset's README."""
    return [s for s in suite_rows if (s.get("ars_properties") or {}).get("generatedBy") == EVALUATORS
            and (s["ars_properties"].get("target") or "").startswith(package_of(name))]


def suite_inventory(name, suite_rows):
    """'2 release suites; 4 AI evaluation suites, run with the AI evaluators'."""
    count = len(evaluation_suites(name, suite_rows))
    return f"{len(release_suites(name, suite_rows))} release suites" + (
        f"; {count} AI evaluation suites, run with the AI evaluators" if count else "")


def suites_not_asked(name, suite_rows):
    count = len(release_suites(name, suite_rows))
    return check("off", f"{count} available" if count else "-", "not asked for: " + suite_inventory(name, suite_rows))


def plan_suites(names, metas, suite_rows, allow_models):
    """{asset: (suites, None)}, or {asset: ([], why they won't run)}, for each asset named by --suites."""
    plan = {}
    for name in names:
        suites = release_suites(name, suite_rows)
        if not suites:
            plan[name] = ([], f"no native release suites ({package_of(name)}tests.*) in the namespace; "
                              + suite_inventory(name, suite_rows))
        elif metas[name]["callsModels"] and not allow_models:
            plan[name] = ([], "the asset calls models: add --allow-model-calls to run its suites")
        else:
            plan[name] = (suites, None)
    return plan


def suite_outcome(tests, reports):
    """(passed, failures) for one suite run: a test passes when its report ended cleaned, with no failures."""
    by_name = {r.get("name"): r for r in reports}
    passed, failures = 0, []
    for test in tests:
        report = by_name.get(test)
        if report is None or not report.get("endTime"):
            failures.append(f"{short(test)}: no finished report")
        elif report.get("failures") or report.get("status") != "cleaned":
            reasons = [str((f or {}).get("reason") or f) for f in report.get("failures") or []]
            failures.append(f"{short(test)}: {clip((reasons or ['ended ' + str(report.get('status'))])[0], 300)}")
        else:
            passed += 1
    return passed, failures


def run_suite(server, suite, sleep=time.sleep, clock=time.monotonic):
    """Starts one native suite run, waits for every test's report, and returns (passed, failures)."""
    first = server.start_suite(suite["name"], suite["tests"][0]) or {}
    run_id = (first.get("ars_properties") or {}).get("testSuiteId")
    if run_id:
        qual = {"ars_properties.testSuiteId": run_id}
    elif first.get("startTime"):
        qual = {"testSuiteName": suite["name"], "startTime": {"$gte": first["startTime"]}}
    else:
        return 0, [f"{short(suite['name'])}: the server didn't say which run it started"]
    deadline = clock() + SUITE_TIMEOUT
    while True:
        reports = server.select("system.testreports", qual, ["name", "status", "endTime", "failures"])
        finished = {r.get("name") for r in reports if r.get("endTime")}
        if set(suite["tests"]) <= finished:
            return suite_outcome(suite["tests"], reports)
        if clock() >= deadline:
            passed, failures = suite_outcome(suite["tests"], reports)
            return passed, failures + [f"{short(suite['name'])}: timed out after {SUITE_TIMEOUT // 60} min; "
                                       "the run may still be going"]
        sleep(POLL_SECONDS)


def running_tests(server):
    """Native tests in the namespace that started in the last hour and haven't finished."""
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)).isoformat()
    rows = server.select("system.testreports", {"endTime": {"$exists": False}, "startTime": {"$gte": since}},
                         ["name"])
    return [r.get("name") for r in rows]


def run_asset_suites(server, suites, calls_models, sleep, clock):
    """Runs one asset's release suites in turn; the check passes when every test of every suite passed."""
    passed = total = 0
    failures, incomplete = [], []
    for suite in suites:
        try:
            busy = running_tests(server)
            if busy:
                incomplete.append(f"{short(suite['name'])} (not started: another native test is running, "
                                  f"{short(busy[0])})")
                continue
            print(f"running {suite['name']} ({len(suite['tests'])} tests)")
            p, f = run_suite(server, suite, sleep, clock)
        except RuntimeError as e:
            incomplete.append(f"{short(suite['name'])} (error: {clip(str(e), 200)})")
            continue
        passed, total, failures = passed + p, total + len(suite["tests"]), failures + f
    detail = f"{len(suites) - len(incomplete)} of {len(suites)} suites ran, {passed}/{total} tests passed"
    if calls_models:
        detail += "; model calls: not counted (native test reports don't record them)"
    if incomplete:
        detail += "; incomplete: " + ", ".join(incomplete)
    if failures:
        detail += "; failed: " + "; ".join(failures)
    status = "fail" if failures else ("skip" if incomplete else "pass")
    return check(status, f"{passed}/{total}" if total else "not run", clip(detail, 900))


def take_lock(lock, owner):
    """Creates the lock directory and its owner.txt. Returns None, or why the lock can't be taken."""
    try:
        lock.mkdir()
    except FileExistsError:
        holder = lock / "owner.txt"
        return "the lock is held: " + (holder.read_text(encoding="utf-8").strip() if holder.exists() else str(lock))
    try:
        (lock / "owner.txt").write_text(owner, encoding="utf-8")
    except OSError as e:
        lock.rmdir()
        return f"couldn't write the lock's owner.txt: {e}"
    return None


def lock_is_ours(lock, owner):
    holder = lock / "owner.txt"
    return lock.is_dir() and holder.exists() and holder.read_text(encoding="utf-8") == owner


def release_lock(lock, owner, sleep=time.sleep):
    """Deletes the lock, only if it is still ours. Returns whether it did.

    A folder that a sync client watches can refuse removal for a moment after its last file goes (WinError 5
    under OneDrive), so the removal is tried a few times. The last try's OSError is raised."""
    if not lock_is_ours(lock, owner):
        return False
    (lock / "owner.txt").unlink()
    for tries_left in range(LOCK_REMOVE_TRIES - 1, -1, -1):
        try:
            lock.rmdir()
            return True
        except OSError:
            if not tries_left:
                raise
            sleep(LOCK_REMOVE_PAUSE)


def run_planned(server, plan, calls_models, lock, owner, sleep=time.sleep, clock=time.monotonic):
    """Runs the planned suites under the lock, taken and confirmed as a step of its own; {asset: check}."""
    checks = {n: check("skip", "not run", why) for n, (_, why) in plan.items() if why}
    todo = {n: suites for n, (suites, why) in plan.items() if not why}
    if not todo:
        return checks
    if lock is not None:
        why = take_lock(lock, owner)
        if why is None and not lock_is_ours(lock, owner):
            why = f"{lock} didn't read back as this run's lock"
        if why:
            return {**checks, **{n: check("skip", "not run", why) for n in todo}}
        print(f"took the lock {lock}")
    try:
        for name, suites in todo.items():
            checks[name] = run_asset_suites(server, suites, calls_models[name], sleep, clock)
    finally:
        if lock is not None:
            try:
                released = release_lock(lock, owner, sleep)
                print("released the lock" if released else f"warning: left {lock}: it isn't ours")
            except OSError as e:  # the suites have run: their results must still be reported
                print(f"warning: the lock folder {lock} is empty but couldn't be removed ({e}). "
                      "Remove it by hand: it blocks the next run.")
    return checks


# --- recording --------------------------------------------------------------------------------------------------

def json_layout(text):
    """(indent, newline) when text is exactly what render() makes of its JSON; None otherwise."""
    lines = text.replace("\r\n", "\n").split("\n", 2)
    indent = len(lines[1]) - len(lines[1].lstrip(" ")) if len(lines) > 1 else 0
    if not indent:
        return None
    layout = (indent, "\r\n" if "\r\n" in text else "\n")
    try:
        return layout if render(json.loads(text), layout) == text else None
    except json.JSONDecodeError:
        return None


def render(data, layout):
    indent, newline = layout
    return (json.dumps(data, indent=indent, ensure_ascii=False) + "\n").replace("\n", newline)


def overall(statuses):
    """The schema's result for the checks that ran: pass, fail, or partial when they disagree."""
    ran = [s for s in statuses if s in ("pass", "fail")]
    return "pass" if all(s == "pass" for s in ran) else ("fail" if all(s == "fail" for s in ran) else "partial")


def verification_entry(result, label, namespace, date, evidence):
    """The asset.json verification for a run: healthCheck, and release suite when the suites ran.

    The schema has no name for the compile check, so it isn't listed, but a failing compile still fails the
    result, and the evidence says so.
    """
    checks = result["checks"]
    ran = {"healthCheck": checks["healthCheck"]["status"]}
    if checks["suites"]["status"] in ("pass", "fail"):
        ran["release suite"] = checks["suites"]["status"]
    statuses = list(ran.values()) + [checks["compile"]["status"]]
    return {"version": result["installed"], "build": label, "namespace": namespace, "date": date,
            "checks": list(ran), "result": overall(statuses), "evidence": evidence}


def evidence_text(result, run_file, build_note):
    checks = result["checks"]
    parts = [f"tools/reverify.py, {run_file}", "healthCheck: " + checks["healthCheck"]["detail"]]
    if checks["compile"]["status"] in ("pass", "fail"):
        parts.append("compile: " + checks["compile"]["detail"])
    parts.append("GenAI flows: " + checks["flows"]["detail"])
    if checks["suites"]["status"] in ("pass", "fail"):
        parts.append("release suites: " + checks["suites"]["detail"])
    return clip("; ".join(parts + ["build: " + build_note]), 700)


def record(path, entry):
    """Writes entry at the top of asset.json's verifications. Returns what happened, for the report."""
    errors = []
    check_assets.validate(entry, VERIFICATION_SCHEMA, "entry", errors)
    if errors:
        return "not recorded: " + "; ".join(errors)
    text = path.read_bytes().decode("utf-8")
    layout = json_layout(text)
    if layout is None:
        return "not recorded: writing would change asset.json's JSON layout"
    meta = json.loads(text)
    same = lambda v: {k: x for k, x in v.items() if k != "evidence"}
    newest = meta["verifications"][0] if meta["verifications"] else None
    if newest and same(newest) == same(entry):
        return "already recorded: the newest entry has the same version, build, date, checks and result"
    if newest and newest["date"] > entry["date"]:
        return f"not recorded: the newest entry is dated {newest['date']}, after {entry['date']}"
    meta["verifications"].insert(0, entry)
    if path.read_bytes().decode("utf-8") != text:
        return "not recorded: asset.json changed during the run"
    temporary = path.with_name(path.name + ".reverify.tmp")
    temporary.write_bytes(render(meta, layout).encode("utf-8"))
    os.replace(temporary, path)
    return f"recorded: {entry['result']}"


def record_all(assets, results, label, namespace, date, run_file, build_note):
    """Records a verification in each asset.json whose version is the installed one; 'asset: outcome' lines."""
    by_name = {r["name"]: r for r in results}
    lines = []
    for folder, meta in assets:
        r = by_name[meta["name"]]
        if r["installed"] != meta["version"]:
            outcome = f"not recorded: {r['installed'] or 'nothing'} is installed, not {meta['version']}"
        else:
            entry = verification_entry(r, label, namespace, date, evidence_text(r, run_file, build_note))
            outcome = record(folder / "asset.json", entry)
        lines.append(f"{short(meta['name'])}: {outcome}")
    return lines


def save_run(folder, run):
    """Writes runs/<stamp>.json and latest.json; returns the run file's path as the evidence cites it."""
    run_file = folder / "runs" / f"{run['stamp']}.json"
    run_file.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(run, indent=2, ensure_ascii=False) + "\n"
    run_file.write_text(text, encoding="utf-8")
    (folder / "latest.json").write_text(text, encoding="utf-8")
    run_file = run_file.resolve()
    return (run_file.relative_to(WORKSPACE) if run_file.is_relative_to(WORKSPACE) else run_file).as_posix()


# --- output and main --------------------------------------------------------------------------------------------

def header(namespace, state, label, build_note, diff, since):
    """The lines above the table: the build, and the namespace's GenAI flows."""
    findings = {k: f for k, flow in state["flows"].items() if (f := known_bad(flow))}
    changes = "first snapshot" if diff is None else (
        f"since {since}: {len(diff['added'])} added, {len(diff['removed'])} removed, {len(diff['changed'])} changed")
    named = sorted({x for f in findings.values() for x in f})
    return [f"Namespace {namespace}, build {label} (built {state['build'].get('buildDate', '?')}): {build_note}",
            f"GenAI flows: {len(state['flows'])}, {changes}; {len(findings)} import a module known to fail"
            + (f" ({', '.join(named)})" if named else "")]


def table(results):
    rows = [COLUMNS] + [(short(r["name"]), *(r["checks"][c]["summary"] for c in CELLS), r["lastRecorded"],
                         r["result"]) for r in results]
    widths = [max(len(row[i]) for row in rows) for i in range(len(COLUMNS))]
    lines = ["  ".join(cell.ljust(w) for cell, w in zip(row, widths)).rstrip() for row in rows]
    return lines[:1] + ["  ".join("-" * w for w in widths)] + lines[1:]


def details(results):
    """The reasons behind every fail, warn and skip, asset by asset."""
    lines = []
    for r in results:
        notes = [f"    {name}: {r['checks'][name]['detail']}" for name in CELLS
                 if r["checks"][name]["status"] in ("fail", "warn", "skip")]
        if notes:
            lines += [short(r["name"])] + notes
    return lines


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--namespace", default=NAMESPACE, help=f"the namespace to check (default {NAMESPACE})")
    parser.add_argument("--catalog", default=check_assets.CATALOG, help="the catalog the assets come from")
    parser.add_argument("--asset", nargs="+", default=[], metavar="NAME", help="check only these assets")
    parser.add_argument("--save", action="store_true", help="keep the run and its flow snapshot in --results")
    parser.add_argument("--record", action="store_true", help="--save, and write a verification to each asset.json")
    parser.add_argument("--suites", nargs="+", default=[], metavar="NAME", help="run these assets' release suites")
    parser.add_argument("--allow-model-calls", action="store_true", help="also run suites of assets that call models")
    parser.add_argument("--results", type=pathlib.Path, default=RESULTS,
                        help="where runs are saved (default verification/)")
    parser.add_argument("--harness", type=pathlib.Path, metavar="PATH",
                        help="the Vantiq harness's vq.py, to check that each asset's package compiles")
    args = parser.parse_args(argv)
    if args.record and not args.results.resolve().is_relative_to(WORKSPACE):
        parser.error("--record needs --results inside the workspace, so the evidence path resolves")
    if args.harness and not args.harness.is_file():
        parser.error(f"--harness {args.harness} isn't a file")
    return args


def run(args, server, assets, problems, now):
    """The whole re-verification on a connected server, with args.suites already resolved. Returns the exit code."""
    stamp, when, date = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y-%m-%dT%H:%M:%SZ"), now.strftime("%Y-%m-%d")
    metas = {meta["name"]: meta for _, meta in assets}
    suite_names = args.suites
    folder = args.results / args.namespace
    previous = load_previous(folder)
    state = read_namespace(server, args.catalog)
    label = build_label(state["build"])
    changed, build_note = check_build(label, previous)
    diff = diff_flows(previous["flows"], state["flows"]) if previous else None
    since = previous["time"] if previous else None
    results = [verify_asset(server, meta, state, diff, since, args.namespace) for _, meta in assets]
    for r in results:
        r["checks"]["compile"] = check_compile(r["name"], args.harness, args.namespace, server.secrets)

    plan = plan_suites(suite_names, metas, state["suites"], args.allow_model_calls)
    owner = (f"tools/reverify.py, native release suites of {', '.join(map(short, suite_names))} "
             f"in {args.namespace}, pid {os.getpid()}, from {when}\n")
    ran = run_planned(server, plan, {n: metas[n]["callsModels"] for n in plan}, LOCKS.get(args.namespace), owner)
    for r in results:
        r["checks"]["suites"] = ran.get(r["name"]) or suites_not_asked(r["name"], state["suites"])
        r["result"] = asset_result(r)

    lines = header(args.namespace, state, label, build_note, diff, since) + [""] + table(results) + [""]
    lines += details(results) + [f"FAIL  {name}: {problem}" for name, problem in problems]
    if args.save or args.record:
        run_file = save_run(folder, {"tool": "tools/reverify.py", "stamp": stamp, "time": when,
                                     "namespace": args.namespace, "build": dict(state["build"], label=label),
                                     "previousRun": since, "buildChanged": changed, "flows": state["flows"],
                                     "flowChanges": diff, "assets": {r["name"]: r for r in results}})
        lines += ["", f"saved {run_file}"]
        if args.record:
            lines += record_all(assets, results, label, args.namespace, date, run_file, build_note)
    else:
        lines += ["", "nothing written (--save keeps the run, --record also writes asset.json verifications)"]
    print("\n".join(lines))

    suites_missing = any(r["checks"]["suites"]["status"] == "skip" for r in results)
    return 1 if problems or suites_missing or any(r["result"] != "pass" for r in results) else 0


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args(argv)
    assets, problems = load_assets()
    if args.asset:
        wanted = set(resolve(args.asset, [meta["name"] for _, meta in assets]))
        assets = [(folder, meta) for folder, meta in assets if meta["name"] in wanted]
        problems = []
    args.suites = resolve(args.suites, [meta["name"] for _, meta in assets])
    url, auth = load_endpoint()
    token = auth.split()[-1]
    try:
        server = Server(Mcp(url, auth), args.namespace, [token], allow_test_runs=bool(args.suites))
        code = run(args, server, assets, problems, datetime.datetime.now(datetime.timezone.utc))
    except (RuntimeError, OSError) as e:
        sys.exit(f"error: {redact(str(e), [token])}")
    sys.exit(code)


if __name__ == "__main__":
    main()
