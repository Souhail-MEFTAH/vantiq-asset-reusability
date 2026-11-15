"""Loads Alert-to-Action's release suite (tests/release-suite.json) into a namespace, runs the named suites
one after another as native Vantiq test runs, and prints each test's result from system.testreports.

Usage:
    python -I tests/run_release_suite.py <namespace> [--load] [suite ...]

--load upserts the tests, the suites and the helper service's procedures first, and stops before running
anything if a helper doesn't compile against the installed asset. Without suite names it only loads. A namespace runs one native test at a time, so take the Test2 lock before running there.
Writes nothing but test definitions and runs; the token comes from the workspace's .mcp.json.
"""
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
WORKSPACE = HERE.parent.parent
sys.path.insert(0, str(WORKSPACE / "tools"))
from sync_project import Mcp, load_endpoint  # noqa: E402

PREFIX = "com.vantiq.accel.ops.tests."


def call(mcp, tool, args, tries=3):
    for attempt in range(tries):
        try:
            return mcp.call(tool, args)
        except Exception as e:  # network hiccups: retry, then give up
            if attempt == tries - 1 or "concurrent.test.runs" in str(e):
                raise
            time.sleep(5)


def load(mcp, ns, doc):
    broken = []
    for f in sorted((HERE / "procedures").glob("*.vail")):
        src = f.read_text(encoding="utf-8")
        name = "com.vantiq.accel.ops." + f.stem.replace("_", ".", 1)
        res = call(mcp, "upsert", {"resource": "procedures", "namespace": ns, "instance": {"name": name, "script": src}})
        errs = [e for e in (res.get("vailErrors") or []) if e.get("severity") == "ERROR"]
        print("procedure", name, "ERRORS " + json.dumps(errs)[:300] if errs else "ok")
        if errs:
            broken.append(name)
    if broken:
        # A helper that doesn't compile against the installed asset would fail its tests for the wrong
        # reason, so nothing more is loaded or run.
        sys.exit("These helpers don't compile against the installed asset: " + ", ".join(broken))
    service = json.loads((HERE / "helpers-service.json").read_text(encoding="utf-8"))
    call(mcp, "upsert", {"resource": "system.services", "namespace": ns, "instance": service})
    for suite in doc["suites"]:
        for t in suite["testDefinitions"]:
            call(mcp, "upsert", {"resource": "system.tests", "namespace": ns, "instance": t})
        call(mcp, "upsert", {"resource": "system.testsuites", "namespace": ns,
                             "instance": {"name": suite["name"], "resource": suite["resource"], "tests": suite["tests"]}})
        print("suite", suite["name"], len(suite["tests"]), "tests loaded")


def run(mcp, ns, suite):
    while True:
        try:
            call(mcp, "insert", {"resource": "system.testreports", "namespace": ns,
                                 "instance": {"name": suite["tests"][0], "testSuiteName": suite["name"]}})
            break
        except RuntimeError as e:
            if "concurrent.test.runs" not in str(e):
                raise
            print("  another test is running; waiting 20 s")
            time.sleep(20)
    started = time.time()
    names = suite["tests"]
    results = {}
    while len(results) < len(names) and time.time() - started < 1800:
        time.sleep(10)
        for name in names:
            if name in results:
                continue
            r = call(mcp, "select", {"resource": "system.testreports", "namespace": ns, "qual": {"name": name},
                                     "options": {"sort": {"startTime": -1}, "limit": 1},
                                     "props": ["status", "startTime", "endTime", "failures", "successes", "ars_properties"]})
            rows = r.get("results") or []
            if rows and rows[0].get("endTime") and rows[0]["startTime"] >= time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(started - 5)):
                results[name] = rows[0]
    passed = 0
    for name in names:
        row = results.get(name)
        if row is None:
            print(f"  {name[len(PREFIX):]}: no finished report")
            continue
        fails = row.get("failures") or []
        ok = not fails
        passed += ok
        secs = time.mktime(time.strptime(row["endTime"][:19], "%Y-%m-%dT%H:%M:%S")) - time.mktime(time.strptime(row["startTime"][:19], "%Y-%m-%dT%H:%M:%S"))
        print(f"  {name[len(PREFIX):]}: {'PASS' if ok else 'FAIL'} in {int(secs)} s, {len(row.get('successes') or [])} outputs received")
        for f in fails:
            print("     ", json.dumps({k: f.get(k) for k in ("resource", "resourceId", "reason", "eventObj")})[:400])
    print(f"{suite['name'][len(PREFIX):]}: {passed}/{len(names)} passed")
    return passed, len(names)


def main():
    ns = sys.argv[1]
    args = sys.argv[2:]
    doc = json.loads((HERE / "release-suite.json").read_text(encoding="utf-8"))
    mcp = Mcp(*load_endpoint())
    if "--load" in args:
        load(mcp, ns, doc)
    wanted = [a for a in args if not a.startswith("--")]
    total = [0, 0]
    for suite in doc["suites"]:
        if suite["name"][len(PREFIX):] in wanted:
            p, n = run(mcp, ns, suite)
            total[0] += p
            total[1] += n
    if wanted:
        print(f"TOTAL {total[0]}/{total[1]} passed")


if __name__ == "__main__":
    main()
