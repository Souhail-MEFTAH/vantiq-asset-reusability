"""Offline tests for tools/reverify.py: parsing, flow diffs, checks, suites, the lock, recording and the guard.

No server is needed: a fake MCP client stands in for sync_project.Mcp behind the runner's real Server guard.

Usage:
    python -I tools/test_reverify.py [-v]
"""
import argparse
import contextlib
import copy
import datetime
import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True  # keep tools/ free of __pycache__
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_assets  # noqa: E402
import reverify  # noqa: E402

HUB, KIT, SHIM, OPS = ("com.vantiq.accel.notify.Hub", "com.vantiq.accel.mcpclient.ClientKit",
                       "com.vantiq.accel.mcp.ServerKit", "com.vantiq.accel.ops.AlertToAction")
BUILD = {"buildVersion": "1.45.0-SNAPSHOT", "buildCommit": "11bf5b9059e8746781ec", "buildDate": "Tue Nov 10"}
OLD_IMPORT = "from langchain_core.runnables import RunnablePassthrough"
BAD_IMPORT = "from vantiq.template_helpers import create_passthrough"
NOW = datetime.datetime(2026, 11, 15, 21, 0, 0, tzinfo=datetime.timezone.utc)
TOKEN = "s3cr3t-token-value"


def make_meta(name, version, calls_models=False, verifications=()):
    """A complete asset.json that passes the schema."""
    return {"schemaVersion": "1.0", "name": name, "title": "Test asset", "formerTitle": None, "version": version,
            "class": "Building block", "stage": "Validation", "wave": "0 Harden", "supportLabel": "Not listed",
            "badges": [], "owner": None, "backup": None, "summary": "A test asset that does one useful thing.",
            "dependsOn": [], "callsModels": calls_models, "agentic": False, "evaluationExempt": None,
            "packaging": {"cloud": "verified", "edgeDocker": "expected", "edgeJar": "no"},
            "readme": "README.md", "notes": "NOTES.md", "verifications": list(verifications)}


def verification(date, version="0.2.4", build="1.45.0-SNAPSHOT 59dfc4d", result="pass"):
    return {"version": version, "build": build, "namespace": "NS", "date": date, "checks": ["install", "healthCheck"],
            "result": result, "evidence": "NOTES.md"}


def project(name, version, services):
    return {"name": name, "options": {"description": f"An asset. Version {version}."},
            "visibleResources": [{"resourceReference": f"/services/{s}"} for s in services]
            + [{"resourceReference": f"/types/{name}.Row"}]}


def flow(service, name, imports=(OLD_IMPORT,), script="def f(): pass", version=1, modified="2026-10-25T00:00:00Z"):
    return {"serviceName": service, "name": name, "imports": list(imports), "script": script,
            "runtimeVersion": 2, "ars_version": version, "ars_modifiedAt": modified}


def release_suite(name, tests):
    return {"name": name, "tests": list(tests)}


class FakeClient:
    """Stands in for sync_project.Mcp: answers tools/call from tables, and logs every call it gets."""

    def __init__(self, tables, procedures, reports=None):
        self.tables, self.procedures, self.reports = tables, procedures, reports
        self.calls = []

    def call(self, tool, arguments):
        self.calls.append((tool, copy.deepcopy(arguments)))
        if tool == "select":
            if arguments["resource"] == "system.testreports":
                return {"results": self.reports(arguments.get("qual") or {}), "hasMore": False}
            first = "page" not in arguments["options"]
            return {"results": self.tables.get(arguments["resource"], []) if first else [], "hasMore": False}
        if tool == "execute":
            value = self.procedures[arguments["resourceId"]]
            if isinstance(value, Exception):
                raise value
            return value
        if tool == "insert":
            return {"name": arguments["instance"]["name"], "startTime": "2026-11-15T21:00:01Z",
                    "ars_properties": {"testSuiteId": arguments["instance"]["testSuiteName"] + "_0"}}
        raise AssertionError(f"unexpected tool {tool}")


def namespace_tables(flows=(), suites=()):
    return {
        "system.projects": [project(HUB, "0.2.4", [HUB]), project(KIT, "0.3.1", [KIT, KIT + "Admin"]),
                            project(SHIM, "0.1.4", [SHIM]), project(OPS, "0.2.0", [OPS])],
        "ArsCatalogEntry": [{"name": HUB, "description": "Hub. Version 0.2.4.", "version": 7},
                            {"name": KIT, "description": "Kit. Version 0.3.1.", "version": 9},
                            {"name": SHIM, "description": "Shim. Version 0.1.4.", "version": 5},
                            {"name": OPS, "description": "Ops. Version 0.2.0.", "version": 11}],
        "procedures": [{"serviceName": s} for s in (HUB, KIT, SHIM, OPS)],
        "system.genaiflows": list(flows),
        "system.testsuites": list(suites),
    }


def health_results():
    return {"Context.buildInfo": BUILD,
            HUB + ".healthCheck": {"healthy": True},
            KIT + ".healthCheck": {"healthy": False, "issues": ["Server echo: the tool list could not be read."]},
            SHIM + ".healthCheck": {"healthy": True},
            OPS + ".healthCheck": {"healthy": True}}


def kit_flows(imports=(BAD_IMPORT,)):
    return [flow("com.vantiq.accel.mcpclient.McpServers", "echo_listTools", imports),
            flow("com.vantiq.accel.mcpclient.McpServers", "echo_ask", imports),
            flow("com.vantiq.accel.mcp.Shim", "describe")]


class TempWorkspace:
    """Asset folders with asset.json files, and a results folder, under a temporary directory."""

    def __init__(self, test, metas, layout=(2, "\r\n")):
        self.directory = tempfile.TemporaryDirectory()
        test.addCleanup(self.directory.cleanup)
        self.root = pathlib.Path(self.directory.name)
        self.assets = []
        for meta in metas:
            folder = self.root / meta["name"]
            folder.mkdir()
            (folder / "asset.json").write_bytes(reverify.render(meta, layout).encode("utf-8"))
            self.assets.append((folder, meta))

    def asset_json(self, name):
        return json.loads((self.root / name / "asset.json").read_text(encoding="utf-8"))


def run_args(results, **overrides):
    values = dict(namespace="NS", catalog="Catalog", asset=[], save=False, record=False, suites=[],
                  allow_model_calls=False, results=results, harness=None)
    values.update(overrides)
    return argparse.Namespace(**values)


def quietly(function, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        value = function(*args)
    return value, out.getvalue()


def table_rows(out):
    """The printed table's rows by asset, ignoring the detail blocks that follow it."""
    rows = {}
    for line in out.splitlines():
        if line.startswith(("notify.", "mcpclient.", "mcp.", "ops.")):
            rows.setdefault(line.split()[0], line)
    return rows


class ParsingTest(unittest.TestCase):
    def test_version_is_read_from_the_end_of_a_description(self):
        self.assertEqual(reverify.version_in("Started in Version 0.1.0. Now better. Version 0.2.4."), "0.2.4")
        self.assertEqual(reverify.version_in("Docs.\nVersion 0.1.2.\n"), "0.1.2")
        self.assertIsNone(reverify.version_in("Version 0.2.4 is installed"))
        self.assertIsNone(reverify.version_in(None))

    def test_build_label_uses_the_short_commit(self):
        self.assertEqual(reverify.build_label(BUILD), "1.45.0-SNAPSHOT 11bf5b9")
        self.assertEqual(reverify.build_label({}), "? ?")

    def test_flow_keys_follow_project_references(self):
        self.assertEqual(reverify.flow_key({"serviceName": "a.b.Svc", "name": "ask"}), "a.b.Svc:ask")
        self.assertEqual(reverify.flow_key({"serviceName": None, "name": "a.b.Component"}), "a.b.Component")

    def test_imported_modules_reads_both_import_forms(self):
        modules = reverify.imported_modules([BAD_IMPORT, "import vantiq.template_helpers as th", OLD_IMPORT,
                                             "# from nowhere import nothing"])
        self.assertEqual(modules, {"vantiq.template_helpers", "langchain_core.runnables"})

    def test_known_bad_names_the_finding(self):
        self.assertEqual(reverify.known_bad({"imports": [BAD_IMPORT]}), ["B24"])
        self.assertEqual(reverify.known_bad({"imports": [OLD_IMPORT]}), [])

    def test_health_verdict(self):
        self.assertEqual(reverify.health_verdict({"healthy": True, "issues": []}), (True, "healthy"))
        self.assertEqual(reverify.health_verdict({"healthy": False, "issues": ["a", "b"]}), (False, "unhealthy: a; b"))
        self.assertEqual(reverify.health_verdict({"healthy": False}), (False, "unhealthy: no issues listed"))
        self.assertFalse(reverify.health_verdict({"healthy": "true"})[0])
        self.assertIn("no healthy field", reverify.health_verdict(["ok"])[1])

    def test_health_procedures_come_from_visible_services_that_have_one(self):
        procs = reverify.health_procedures(project(KIT, "0.3.1", [KIT, KIT + "Admin"]), {KIT})
        self.assertEqual(procs, [KIT + ".healthCheck"])

    def test_resolve_takes_full_names_and_unique_endings(self):
        names = [HUB, KIT, SHIM]
        self.assertEqual(reverify.resolve(["Hub", "mcpclient.ClientKit", SHIM], names), [HUB, KIT, SHIM])
        with self.assertRaises(SystemExit):
            reverify.resolve(["Kit"], names)  # endings match at a dot only
        with self.assertRaises(SystemExit):
            reverify.resolve(["X"], ["a.b.c.X", "a.b.d.X"])

    def test_last_recorded_is_the_newest_entry_in_the_namespace(self):
        meta = make_meta(HUB, "0.2.4", verifications=[dict(verification("2026-11-15"), namespace="Other"),
                                                      verification("2026-11-01")])
        self.assertEqual(reverify.last_recorded(meta, "NS"), "2026-11-01 59dfc4d pass")
        self.assertEqual(reverify.last_recorded(make_meta(HUB, "0.2.4"), "NS"), "-")


class FlowTest(unittest.TestCase):
    def test_snapshot_hashes_the_script(self):
        a = reverify.snapshot_flows([flow("s.S", "f", script="x")])["s.S:f"]
        b = reverify.snapshot_flows([flow("s.S", "f", script="y")])["s.S:f"]
        self.assertEqual(len(a["scriptSha256"]), 64)
        self.assertNotEqual(a["scriptSha256"], b["scriptSha256"])
        self.assertEqual(a["imports"], [OLD_IMPORT])
        self.assertEqual((a["version"], a["modifiedAt"], a["runtimeVersion"]), (1, "2026-10-25T00:00:00Z", 2))

    def test_diff_reports_added_removed_and_changed_fields(self):
        old = reverify.snapshot_flows([flow("s.S", "kept"), flow("s.S", "gone"), flow("s.S", "moved")])
        new = reverify.snapshot_flows([flow("s.S", "kept"), flow("s.S", "new"),
                                       flow("s.S", "moved", imports=[BAD_IMPORT], version=2)])
        diff = reverify.diff_flows(old, new)
        self.assertEqual(diff["added"], ["s.S:new"])
        self.assertEqual(diff["removed"], ["s.S:gone"])
        self.assertEqual(diff["changed"], {"s.S:moved": ["imports", "version"]})
        self.assertEqual(reverify.diff_flows(new, new), {"added": [], "removed": [], "changed": {}})

    def test_first_snapshot_and_unchanged_flows_pass(self):
        snapshot = reverify.snapshot_flows(kit_flows(imports=[OLD_IMPORT]))
        first = reverify.check_flows(KIT, snapshot, None, None)
        self.assertEqual((first["status"], first["summary"]), ("pass", "2 (first)"))
        same = reverify.check_flows(KIT, snapshot, reverify.diff_flows(snapshot, snapshot), "T0")
        self.assertEqual((same["status"], same["summary"]), ("pass", "2 same"))
        self.assertIn("unchanged since T0", same["detail"])

    def test_a_changed_or_removed_flow_warns(self):
        old = reverify.snapshot_flows(kit_flows(imports=[OLD_IMPORT]))
        new = reverify.snapshot_flows(kit_flows()[:1] + kit_flows()[2:])
        result = reverify.check_flows(KIT, new, reverify.diff_flows(old, new), "T0")
        self.assertEqual(result["status"], "warn")
        self.assertEqual(result["summary"], "1, 2 changed, 1 B24")
        self.assertIn("mcpclient.McpServers:echo_ask (removed)", result["detail"])
        self.assertIn("mcpclient.McpServers:echo_listTools (imports)", result["detail"])

    def test_known_bad_imports_warn_and_are_named(self):
        result = reverify.check_flows(KIT, reverify.snapshot_flows(kit_flows()), None, None)
        self.assertEqual((result["status"], result["summary"]), ("warn", "2 (first), 2 B24"))
        self.assertIn("2 import vantiq.template_helpers (B24): mcpclient.McpServers:echo_ask", result["detail"])

    def test_flows_belong_to_the_package_only(self):
        snapshot = reverify.snapshot_flows(kit_flows())
        self.assertEqual(reverify.check_flows(SHIM, snapshot, None, None)["summary"], "1 (first)")
        self.assertEqual(reverify.check_flows(HUB, snapshot, None, None), reverify.check("pass", "-", "none"))


class CheckTest(unittest.TestCase):
    def test_version_passes_only_when_all_three_agree(self):
        self.assertEqual(reverify.check_version("0.2.4", "0.2.4", "0.2.4", "NS")["status"], "pass")
        behind = reverify.check_version("0.1.0", "0.2.0", "0.2.0", "NS")
        self.assertEqual(behind["status"], "fail")
        self.assertEqual(behind["detail"], "asset.json says 0.1.0, but 0.2.0 is installed")
        self.assertIn("the catalog has 0.2.5", reverify.check_version("0.2.4", "0.2.4", "0.2.5", "NS")["detail"])
        self.assertIn("no catalog entry", reverify.check_version("0.2.4", "0.2.4", None, "NS")["detail"])
        self.assertEqual(reverify.check_version("0.2.4", None, "0.2.4", "NS")["detail"], "not installed in NS")

    def test_build_change_is_flagged_against_the_saved_run(self):
        previous = {"build": {"label": "1.45.0-SNAPSHOT 59dfc4d"}, "time": "T0"}
        self.assertEqual(reverify.check_build("1.45.0 abc1234", None), (None, "no saved run to compare with"))
        self.assertEqual(reverify.check_build("1.45.0-SNAPSHOT 59dfc4d", previous)[0], False)
        changed, note = reverify.check_build("1.45.0 abc1234", previous)
        self.assertTrue(changed)
        self.assertIn("CHANGED from 1.45.0-SNAPSHOT 59dfc4d", note)

    def test_health_check_calls_each_procedure(self):
        procedures = dict(health_results(), **{KIT + "Admin.healthCheck": RuntimeError("HTTP 500")})
        server = reverify.Server(FakeClient({}, procedures), "NS")
        self.assertEqual(reverify.check_health(server, [HUB + ".healthCheck"])["summary"], "healthy")
        failed = reverify.check_health(server, [KIT + ".healthCheck", KIT + "Admin.healthCheck"])
        self.assertEqual(failed["status"], "fail")
        self.assertIn("mcpclient.ClientKit.healthCheck unhealthy: Server echo", failed["detail"])
        self.assertIn("mcpclient.ClientKitAdmin.healthCheck the call failed: HTTP 500", failed["detail"])
        self.assertEqual(reverify.check_health(server, [])["status"], "fail")

    def test_asset_result_fails_on_fail_only(self):
        result = {"checks": {"a": reverify.check("pass", "", ""), "b": reverify.check("warn", "", ""),
                             "c": reverify.check("off", "", ""), "d": reverify.check("skip", "", "")}}
        self.assertEqual(reverify.asset_result(result), "pass")
        result["checks"]["e"] = reverify.check("fail", "", "")
        self.assertEqual(reverify.asset_result(result), "FAIL")


class CompileTest(unittest.TestCase):
    """The compile check calls the Vantiq harness's `vq.py health --json`; a fake runner stands in for it."""

    @staticmethod
    def harness(stdout="", stderr="", code=0, error=None):
        calls = []

        def run(command, **options):
            calls.append((command, options))
            if error:
                raise error
            return reverify.subprocess.CompletedProcess(command, code, stdout, stderr)

        return run, calls

    def test_off_without_a_harness(self):
        self.assertEqual(reverify.check_compile(HUB, None, "NS")["status"], "off")

    def test_a_clean_package_passes(self):
        run, calls = self.harness(json.dumps({"namespace": "NS", "clean": True, "errors": {}}))
        result = reverify.check_compile(HUB, pathlib.Path("vq.py"), "NS", run=run)
        self.assertEqual((result["status"], result["summary"]), ("pass", "clean"))
        command, options = calls[0]
        self.assertEqual(command[1:], ["-I", "-B", "vq.py", "health", str(reverify.WORKSPACE),
                                       "com.vantiq.accel.notify", "--json"])
        self.assertEqual(options["timeout"], reverify.HARNESS_TIMEOUT)

    def test_compile_errors_fail_and_are_listed(self):
        vail_error = {"compilerPhase": "binding", "severity": "ERROR",
                      "error": {"code": "io.vantiq.x", "message": "missing the required parameter removed"},
                      "location": {"startPosition": {"line": 32, "column": 18}}}
        doc = {"namespace": "NS", "clean": False,
               "errors": {"procedure/Hub.notify": ["line 3: bad"], "procedure/Tests.rules": [vail_error, vail_error]}}
        result = reverify.check_compile(HUB, pathlib.Path("vq.py"), "NS", run=self.harness(json.dumps(doc))[0])
        self.assertEqual((result["status"], result["summary"]), ("fail", "2 errors"))
        self.assertEqual(result["detail"], "com.vantiq.accel.notify (vq.py health): procedure/Hub.notify: line 3: bad; "
                         "procedure/Tests.rules: missing the required parameter removed (line 32) (and 1 more)")

    def test_another_namespace_or_no_json_fails(self):
        other = self.harness(json.dumps({"namespace": "Elsewhere", "clean": True}))[0]
        result = reverify.check_compile(HUB, pathlib.Path("vq.py"), "NS", run=other)
        self.assertIn("read Elsewhere, not NS", result["detail"])
        broken = self.harness(stderr=f"no connection for Bearer {TOKEN}", code=2)[0]
        result = reverify.check_compile(HUB, pathlib.Path("vq.py"), "NS", [TOKEN], run=broken)
        self.assertEqual(result["status"], "fail")
        self.assertIn("printed no JSON (exit 2)", result["detail"])
        self.assertNotIn(TOKEN, result["detail"])
        slow = self.harness(error=reverify.subprocess.TimeoutExpired("vq.py", 300))[0]
        self.assertEqual(reverify.check_compile(HUB, pathlib.Path("vq.py"), "NS", run=slow)["summary"], "error")


class SuiteTest(unittest.TestCase):
    ROWS = [release_suite("com.vantiq.accel.itsm.tests.ReleaseSuite", ["t1", "t2"]),
            {"name": "com.vantiq.accel.itsm.tests.ReleaseTests.x_UnitTestSuite", "tests": [],
             "ars_properties": {"isGenerated": True}},
            release_suite("com.vantiq.accel.itsmx.tests.Other", ["t9"]),
            {"name": "com.vantiq.accel.eval.tests.ops_judge", "tests": ["e1"],
             "ars_properties": {"generatedBy": reverify.EVALUATORS, "target": OPS.rsplit(".", 1)[0] + ".Triage.run"}}]

    def test_release_and_evaluation_suites_are_told_apart(self):
        itsm = "com.vantiq.accel.itsm.TicketActions"
        self.assertEqual([s["name"] for s in reverify.release_suites(itsm, self.ROWS)],
                         ["com.vantiq.accel.itsm.tests.ReleaseSuite"])
        self.assertEqual([s["name"] for s in reverify.evaluation_suites(OPS, self.ROWS)],
                         ["com.vantiq.accel.eval.tests.ops_judge"])
        self.assertEqual(reverify.release_suites(reverify.EVALUATORS, self.ROWS), [])  # same package, generated
        self.assertEqual(reverify.suites_not_asked(itsm, self.ROWS)["summary"], "1 available")

    def test_plan_needs_suites_and_a_model_opt_in(self):
        itsm = "com.vantiq.accel.itsm.TicketActions"
        rows = self.ROWS + [release_suite("com.vantiq.accel.ops.tests.release_happy", ["r1"])]
        metas = {itsm: {"callsModels": False}, OPS: {"callsModels": True}, HUB: {"callsModels": False}}
        plan = reverify.plan_suites([itsm, OPS, HUB], metas, rows, allow_models=False)
        self.assertIsNone(plan[itsm][1])
        self.assertIn("--allow-model-calls", plan[OPS][1])
        self.assertIn("no native release suites", plan[HUB][1])
        self.assertIsNone(reverify.plan_suites([OPS], metas, rows, allow_models=True)[OPS][1])

    def test_suite_outcome(self):
        reports = [{"name": "t1", "status": "cleaned", "endTime": "e", "failures": []},
                   {"name": "t2", "status": "cleaned", "endTime": "e", "failures": [{"reason": "expected 1"}]},
                   {"name": "t3", "status": "failed", "endTime": "e"},
                   {"name": "t4", "status": "executing"}]
        passed, failures = reverify.suite_outcome(["t1", "t2", "t3", "t4", "t5"], reports)
        self.assertEqual(passed, 1)
        self.assertEqual(failures, ["t2: expected 1", "t3: ended failed", "t4: no finished report",
                                    "t5: no finished report"])

    def test_run_suite_polls_until_every_report_finishes(self):
        polls = []

        def reports(qual):
            polls.append(qual)
            done = len(polls) > 1
            return [{"name": "t1", "status": "cleaned", "endTime": "e", "failures": []},
                    {"name": "t2", "status": "cleaned" if done else "executing", "endTime": "e" if done else None}]

        client = FakeClient({}, {}, reports)
        server = reverify.Server(client, "NS", allow_test_runs=True)
        slept = []
        result = reverify.run_suite(server, release_suite("p.tests.S", ["t1", "t2"]), sleep=slept.append)
        self.assertEqual(result, (2, []))
        self.assertEqual(polls[0], {"ars_properties.testSuiteId": "p.tests.S_0"})
        self.assertEqual(slept, [reverify.POLL_SECONDS])
        self.assertEqual(client.calls[0], ("insert", {"resource": "system.testreports", "namespace": "NS",
                                                      "instance": {"name": "t1", "testSuiteName": "p.tests.S"}}))

    def test_run_suite_gives_up_at_the_timeout(self):
        server = reverify.Server(FakeClient({}, {}, lambda qual: []), "NS", allow_test_runs=True)
        ticks = iter([0, reverify.SUITE_TIMEOUT + 1])
        passed, failures = reverify.run_suite(server, release_suite("p.tests.S", ["t1"]), sleep=lambda s: None,
                                              clock=lambda: next(ticks))
        self.assertEqual(passed, 0)
        self.assertIn("timed out", failures[-1])

    def test_a_running_test_stops_the_suite_from_starting(self):
        client = FakeClient({}, {}, lambda qual: [{"name": "other.test"}] if "endTime" in qual else [])
        server = reverify.Server(client, "NS", allow_test_runs=True)
        result = reverify.run_asset_suites(server, [release_suite("p.tests.S", ["t1"])], False, None, None)
        self.assertEqual(result["status"], "skip")
        self.assertIn("another native test is running", result["detail"])
        self.assertNotIn("insert", [tool for tool, _ in client.calls])


class LockTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.lock = pathlib.Path(directory.name) / "test2-install"

    def test_take_confirm_and_release(self):
        self.assertIsNone(reverify.take_lock(self.lock, "me\n"))
        self.assertTrue(reverify.lock_is_ours(self.lock, "me\n"))
        self.assertTrue(reverify.release_lock(self.lock, "me\n"))
        self.assertFalse(self.lock.exists())

    def test_a_held_lock_is_left_alone(self):
        self.lock.mkdir()
        (self.lock / "owner.txt").write_text("another session\n", encoding="utf-8")
        self.assertEqual(reverify.take_lock(self.lock, "me\n"), "the lock is held: another session")
        self.assertFalse(reverify.release_lock(self.lock, "me\n"))
        self.assertTrue((self.lock / "owner.txt").exists())

    def test_release_tries_again_when_the_folder_is_briefly_held(self):
        self.assertIsNone(reverify.take_lock(self.lock, "me\n"))
        refusals, pauses, rmdir = [PermissionError(5, "Access is denied")] * 2, [], pathlib.Path.rmdir

        def held_at_first(path):
            if refusals:
                raise refusals.pop()
            rmdir(path)

        with mock.patch.object(pathlib.Path, "rmdir", held_at_first):
            self.assertTrue(reverify.release_lock(self.lock, "me\n", pauses.append))
        self.assertEqual(pauses, [reverify.LOCK_REMOVE_PAUSE] * 2)
        self.assertFalse(self.lock.exists())

    def test_results_survive_a_lock_folder_that_cannot_be_removed(self):
        def reports(qual):
            return [] if "endTime" in qual else [{"name": "t1", "status": "cleaned", "endTime": "e", "failures": []}]

        server = reverify.Server(FakeClient({}, {}, reports), "NS", allow_test_runs=True)
        plan = {"a.b.c.D": ([release_suite("a.b.c.tests.S", ["t1"])], None)}

        def refuse(path):
            raise PermissionError(5, "Access is denied")

        with mock.patch.object(pathlib.Path, "rmdir", refuse):
            checks, printed = quietly(reverify.run_planned, server, plan, {"a.b.c.D": False}, self.lock, "me\n",
                                      lambda s: None)
        self.assertEqual(checks["a.b.c.D"]["summary"], "1/1")
        self.assertIn("couldn't be removed", printed)

    def test_suites_run_under_the_lock_and_release_it(self):
        seen = []

        def reports(qual):
            if "endTime" in qual:  # the busy check
                seen.append(self.lock.exists())
                return []
            return [{"name": "t1", "status": "cleaned", "endTime": "e", "failures": []}]

        server = reverify.Server(FakeClient({}, {}, reports), "NS", allow_test_runs=True)
        plan = {"a.b.c.D": ([release_suite("a.b.c.tests.S", ["t1"])], None)}
        checks, _ = quietly(reverify.run_planned, server, plan, {"a.b.c.D": False}, self.lock, "me\n")
        self.assertEqual(checks["a.b.c.D"]["summary"], "1/1")
        self.assertEqual(seen, [True])
        self.assertFalse(self.lock.exists())

    def test_nothing_runs_while_another_session_holds_the_lock(self):
        self.lock.mkdir()
        client = FakeClient({}, {}, lambda qual: [])
        plan = {"a.b.c.D": ([release_suite("a.b.c.tests.S", ["t1"])], None)}
        ticks = iter(range(0, 10 * reverify.SUITE_TIMEOUT, reverify.SUITE_TIMEOUT))  # a run would time out at once
        checks, _ = quietly(reverify.run_planned, reverify.Server(client, "NS", allow_test_runs=True), plan,
                            {"a.b.c.D": False}, self.lock, "me\n", lambda s: None, lambda: next(ticks))
        self.assertEqual(checks["a.b.c.D"]["status"], "skip")
        self.assertEqual(client.calls, [])
        self.assertTrue(self.lock.exists())


class RecordingTest(unittest.TestCase):
    ENTRY = {"version": "0.2.4", "build": "1.45.0-SNAPSHOT 11bf5b9", "namespace": "NS", "date": "2026-11-15",
             "checks": ["healthCheck"], "result": "pass", "evidence": "tools/reverify.py, run.json"}

    def test_json_layout_is_detected_or_refused(self):
        data = {"a": [1, {"b": "é"}]}
        self.assertEqual(reverify.json_layout(reverify.render(data, (2, "\n"))), (2, "\n"))
        self.assertEqual(reverify.json_layout(reverify.render(data, (1, "\r\n"))), (1, "\r\n"))
        self.assertIsNone(reverify.json_layout(json.dumps(data) + "\n"))  # one line
        self.assertIsNone(reverify.json_layout(json.dumps(data, indent=2) + "\n"))  # é escaped
        self.assertIsNone(reverify.json_layout(reverify.render(data, (2, "\n")).rstrip("\n")))  # no final newline

    def test_overall(self):
        self.assertEqual(reverify.overall(["pass", "pass"]), "pass")
        self.assertEqual(reverify.overall(["fail"]), "fail")
        self.assertEqual(reverify.overall(["pass", "fail"]), "partial")

    def test_entries_name_the_checks_that_ran(self):
        result = {"installed": "0.2.4", "checks": {"healthCheck": reverify.check("pass", "", ""),
                                                   "compile": reverify.check("off", "", ""),
                                                   "suites": reverify.check("off", "", "")}}
        entry = reverify.verification_entry(result, "B", "NS", "2026-11-15", "E")
        self.assertEqual((entry["checks"], entry["result"]), (["healthCheck"], "pass"))
        result["checks"]["compile"] = reverify.check("fail", "", "")  # not a schema check, but it counts
        entry = reverify.verification_entry(result, "B", "NS", "2026-11-15", "E")
        self.assertEqual((entry["checks"], entry["result"]), (["healthCheck"], "partial"))
        result["checks"]["compile"] = reverify.check("pass", "", "")
        result["checks"]["suites"] = reverify.check("fail", "", "")
        entry = reverify.verification_entry(result, "B", "NS", "2026-11-15", "E")
        self.assertEqual((entry["checks"], entry["result"]), (["healthCheck", "release suite"], "partial"))
        errors = []
        check_assets.validate(entry, reverify.VERIFICATION_SCHEMA, "entry", errors)
        self.assertEqual(errors, [])

    def test_record_writes_at_the_top_and_keeps_the_layout(self):
        workspace = TempWorkspace(self, [make_meta(HUB, "0.2.4", verifications=[verification("2026-11-01")])])
        path = workspace.root / HUB / "asset.json"
        self.assertEqual(reverify.record(path, dict(self.ENTRY)), "recorded: pass")
        raw = path.read_bytes().decode("utf-8")
        self.assertEqual(reverify.json_layout(raw), (2, "\r\n"))
        meta = json.loads(raw)
        self.assertEqual([v["date"] for v in meta["verifications"]], ["2026-11-15", "2026-11-01"])
        errors = []
        check_assets.validate(meta, check_assets.SCHEMA, "asset", errors)
        self.assertEqual(errors, [])
        self.assertTrue(reverify.record(path, dict(self.ENTRY, evidence="again")).startswith("already recorded"))
        self.assertEqual(path.read_bytes().decode("utf-8"), raw)

    def test_record_refuses_rather_than_reformat_or_misorder(self):
        workspace = TempWorkspace(self, [make_meta(HUB, "0.2.4", verifications=[verification("2026-11-20")])])
        path = workspace.root / HUB / "asset.json"
        self.assertIn("dated 2026-11-20", reverify.record(path, dict(self.ENTRY)))
        self.assertIn("not one of", reverify.record(path, dict(self.ENTRY, checks=["version"])))
        compact = json.dumps(make_meta(HUB, "0.2.4")) + "\n"
        path.write_text(compact, encoding="utf-8")
        self.assertIn("layout", reverify.record(path, dict(self.ENTRY)))
        self.assertEqual(path.read_text(encoding="utf-8"), compact)


class ServerTest(unittest.TestCase):
    def test_select_reads_every_page(self):
        class Paged(FakeClient):
            def call(self, tool, arguments):
                self.calls.append((tool, arguments))
                page = arguments["options"].get("page", 1)
                return {"results": [{"page": page}], "hasMore": page < 3}

        client = Paged({}, {})
        rows = reverify.Server(client, "NS").select("types", {"name": "x"}, ["name"])
        self.assertEqual(rows, [{"page": 1}, {"page": 2}, {"page": 3}])
        self.assertEqual(client.calls[0][1]["qual"], {"name": "x"})
        self.assertNotIn("page", client.calls[0][1]["options"])  # system.projects refuses it

    def test_only_reads_build_info_and_health_checks_are_executed(self):
        client = FakeClient({}, health_results())
        server = reverify.Server(client, "NS")
        self.assertEqual(server.execute("Context.buildInfo"), BUILD)
        self.assertTrue(server.execute(HUB + ".healthCheck")["healthy"])
        for procedure in (HUB + ".notify", KIT + ".regenerate", "Subscriber.installAssembly"):
            with self.assertRaises(PermissionError):
                server.execute(procedure)
        with self.assertRaises(PermissionError):
            server.start_suite("s", "t")
        self.assertEqual([args["resourceId"] for _, args in client.calls], ["Context.buildInfo", HUB + ".healthCheck"])

    def test_errors_never_carry_the_token(self):
        client = FakeClient({}, {"Context.buildInfo": RuntimeError(f"401 for Bearer {TOKEN}")})
        with self.assertRaises(RuntimeError) as caught:
            reverify.Server(client, "NS", [TOKEN]).execute("Context.buildInfo")
        self.assertNotIn(TOKEN, str(caught.exception))
        self.assertIn("Bearer <token>", str(caught.exception))


class RunTest(unittest.TestCase):
    def setUp(self):
        self.workspace = TempWorkspace(self, [make_meta(HUB, "0.2.4"), make_meta(KIT, "0.3.1", calls_models=True),
                                              make_meta(SHIM, "0.1.4"), make_meta(OPS, "0.1.0", calls_models=True)])
        self.results = self.workspace.root / "verification"

    def run_once(self, flows, now=NOW, **overrides):
        client = FakeClient(namespace_tables(flows), health_results(), lambda qual: [])
        server = reverify.Server(client, "NS", [TOKEN], allow_test_runs=bool(overrides.get("suites")))
        args = run_args(self.results, **overrides)
        code, out = quietly(reverify.run, args, server, self.workspace.assets, [], now)
        return code, out, client

    def test_a_default_run_reads_only_and_writes_nothing(self):
        code, out, client = self.run_once(kit_flows())
        self.assertEqual(code, 1)  # the kit is unhealthy and the ops asset.json lags the install
        self.assertEqual({tool for tool, _ in client.calls}, {"select", "execute"})
        executed = {args["resourceId"] for tool, args in client.calls if tool == "execute"}
        self.assertEqual(executed, {"Context.buildInfo"} | {n + ".healthCheck" for n in (HUB, KIT, SHIM, OPS)})
        self.assertFalse(self.results.exists())
        self.assertIn("nothing written", out)
        self.assertIn("no saved run to compare with", out)
        self.assertIn("GenAI flows: 3, first snapshot; 2 import a module known to fail (B24)", out)
        lines = table_rows(out)
        self.assertTrue(lines["notify.Hub"].endswith("pass"))
        self.assertIn("UNHEALTHY", lines["mcpclient.ClientKit"])
        self.assertIn("2 (first), 2 B24", lines["mcpclient.ClientKit"])
        self.assertIn("json 0.1.0 inst 0.2.0 cat 0.2.0", lines["ops.AlertToAction"])
        self.assertNotIn(TOKEN, out)

    def test_a_saved_run_is_the_baseline_for_the_next(self):
        self.run_once(kit_flows(imports=[OLD_IMPORT]), save=True)
        later = NOW + datetime.timedelta(hours=1)
        code, out, _ = self.run_once(kit_flows(), now=later, save=True)
        self.assertIn("unchanged since the run of 2026-11-15T21:00:00Z", out)
        self.assertIn("0 added, 0 removed, 2 changed", out)
        self.assertIn("2, 2 changed, 2 B24", table_rows(out)["mcpclient.ClientKit"])
        self.assertIn("1 same", table_rows(out)["mcp.ServerKit"])
        runs = sorted(p.name for p in (self.results / "NS" / "runs").iterdir())
        self.assertEqual(runs, ["20261115T210000Z.json", "20261115T220000Z.json"])
        latest = json.loads((self.results / "NS" / "latest.json").read_text(encoding="utf-8"))
        self.assertEqual(latest["previousRun"], "2026-11-15T21:00:00Z")
        changed = latest["flowChanges"]["changed"]
        self.assertEqual(changed["com.vantiq.accel.mcpclient.McpServers:echo_ask"], ["imports"])

    def test_record_writes_matching_versions_only(self):
        code, out, _ = self.run_once(kit_flows(), record=True)
        hub = self.workspace.asset_json(HUB)["verifications"][0]
        self.assertEqual({k: hub[k] for k in ("version", "build", "namespace", "date", "checks", "result")},
                         {"version": "0.2.4", "build": "1.45.0-SNAPSHOT 11bf5b9", "namespace": "NS",
                          "date": "2026-11-15", "checks": ["healthCheck"], "result": "pass"})
        self.assertIn("NS/runs/20261115T210000Z.json", hub["evidence"])
        self.assertEqual(self.workspace.asset_json(KIT)["verifications"][0]["result"], "fail")
        self.assertEqual(self.workspace.asset_json(OPS)["verifications"], [])
        self.assertIn("ops.AlertToAction: not recorded: 0.2.0 is installed, not 0.1.0", out)

    def test_requested_suites_that_cannot_run_fail_the_run(self):
        code, out, client = self.run_once([], asset=[], suites=[OPS])
        self.assertEqual(code, 1)
        self.assertIn("suites: no native release suites", out)
        self.assertNotIn("insert", {tool for tool, _ in client.calls})


if __name__ == "__main__":
    unittest.main()
