"""Release suite for com.vantiq.accel.itsm.TicketActions, run as native Vantiq Tests.

Loads the test-only service com.vantiq.accel.itsm.tests.ReleaseTests (this folder) and the suite's native
tests into a namespace, optionally sets the asset's configuration, runs the suite, prints each test's
result, then runs ReleaseTests.throwChecks (the throwing paths, which a native test can't pass) and
removes what the tests created. The service and tests are test material: they aren't part of the
assembly.

Run one configuration per target to cover every adapter, for example:

    python -I tests/run_release.py --namespace AssetReusability_Test2 --load --config '{"target": "mock"}'
    python -I tests/run_release.py --namespace AssetReusability_Test2 --config '{"target": "servicenow", "testMode": true}'

--config replaces the asset's whole install configuration (system.assemblyconfigs, updated by name), so
pass every property the run needs; allowedFields is set to u_site,components when the config omits it.
A namespace runs one native test at a time; in a shared consumer namespace, hold its install lock.
The Vantiq token is read from the workspace's .mcp.json and is never printed.
"""
import argparse
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
WORKSPACE = HERE.parent.parent
sys.path.insert(0, str(WORKSPACE / "tools"))
from sync_project import Mcp, load_endpoint  # noqa: E402
from upsert_vail import procedure_id  # noqa: E402

ASSET = "com.vantiq.accel.itsm.TicketActions"
SERVICE = "com.vantiq.accel.itsm.tests.ReleaseTests"
SUITE = "com.vantiq.accel.itsm.tests.ReleaseSuite"
TICKETS = "com.vantiq.accel.itsm.Tickets"

# Every test is a unit test of one ReleaseTests procedure that returns {passed, failures}. Three also wait
# for events: the concurrent raise for both RaiseResult outcomes, the state change for the ticket events,
# and the scheduled sync for the TicketChanged that the next one-minute tick publishes.
OUTPUTS = {
    "concurrentRaise": [
        {"resource": "services", "resourceId": SERVICE + "/RaiseResult", "validationMethod": "Event Object",
         "eventObj": {"testRun": "concurrent", "ok": True, "created": True}},
        {"resource": "services", "resourceId": SERVICE + "/RaiseResult", "validationMethod": "Event Object",
         "eventObj": {"testRun": "concurrent", "ok": True, "created": False}},
    ],
    "stateChange": [
        {"resource": "services", "resourceId": TICKETS + "/TicketRaised", "validationMethod": "Event Object",
         "eventObj": {"key": "RT-STATE-CHANGE"}},
        {"resource": "services", "resourceId": TICKETS + "/TicketChanged", "validationMethod": "Event Object",
         "eventObj": {"key": "RT-STATE-CHANGE", "status": "resolved", "previousStatus": "open", "closed": False,
                      "context": {"collaborationId": "rt-collab"}}},
        {"resource": "services", "resourceId": TICKETS + "/TicketChanged", "validationMethod": "Event Object",
         "eventObj": {"key": "RT-STATE-CHANGE", "status": "closed", "previousStatus": "resolved", "closed": True}},
    ],
    "scheduledSync": [
        {"resource": "services", "resourceId": TICKETS + "/TicketChanged", "validationMethod": "Event Object",
         "eventObj": {"key": "RT-SCHEDULED-SYNC", "status": "resolved", "previousStatus": "open", "closed": False}},
    ],
}
# A test ends at its timeout when an output hasn't arrived. The scheduled sync's tick can be a minute away.
TIMEOUTS = {"scheduledSync": "120 seconds"}
# concurrentOutcome counts what concurrentRaise left, so it must run right after it.
TESTS = ["keyDeterminism", "approvalMissing", "approvalNotApproved", "approvalExpired", "approvalWrongKey",
         "approvalReused", "idempotentRepeat", "concurrentRaise", "concurrentOutcome", "claimedKey", "foreignTicket",
         "foundInTarget", "stateChange", "syncReadsChanges", "syncRecovers", "adapterMapping", "targetErrors",
         "invalidRequests", "auditTagged", "notesAndQueries", "scheduledSync", "health"]


def test_name(proc):
    return "com.vantiq.accel.itsm.tests.release_" + proc


def load(mcp, ns):
    service = json.loads((HERE / "ReleaseTests.json").read_text(encoding="utf-8"))
    mcp.call("upsert", {"resource": "system.services", "namespace": ns, "instance": service})
    files = sorted(HERE.glob("ReleaseTests_*.vail"))
    # Twice, so procedures that call each other compile once both exist.
    for attempt in (1, 2):
        problems = []
        for f in files:
            source = f.read_text(encoding="utf-8")
            res = mcp.call("upsert", {"resource": "procedures", "namespace": ns,
                                      "instance": {"name": procedure_id(source), "script": source},
                                      "options": {"export": True}})
            errors = [e for e in ((res.get("instance") or {}).get("vailErrors") or []) if e.get("severity") == "ERROR"]
            if errors:
                problems.append(f"{f.name}: {errors[0].get('error', {}).get('message')}")
    if problems:
        raise SystemExit("Test procedures don't compile:\n  " + "\n  ".join(problems))
    for proc in TESTS:
        resource_id = SERVICE + "." + proc
        outputs = [dict(o, outputNum=i) for i, o in enumerate(OUTPUTS.get(proc, []))]
        mcp.call("upsert", {"resource": "system.tests", "namespace": ns, "instance": {
            "name": test_name(proc), "resource": "/procedures/" + resource_id,
            "timeout": TIMEOUTS.get(proc, "60 seconds"),
            "description": "ITSM ticket actions release test: ReleaseTests." + proc + " returns passed true.",
            "inputs": [{"resource": "procedures", "resourceId": resource_id, "eventObj": {},
                        "returnValue": {"passed": True}, "inputNum": 0}],
            "outputs": outputs, "ars_properties": {"suite": SUITE, "asset": ASSET}}})
    mcp.call("upsert", {"resource": "system.testsuites", "namespace": ns, "instance": {
        "name": SUITE, "resource": "/services/" + SERVICE, "tests": [test_name(p) for p in TESTS],
        "description": "Release suite of " + ASSET + ". Run it with tests/run_release.py."}})
    print(f"loaded {len(files)} procedures, {len(TESTS)} tests and the suite into {ns}")


def configure(mcp, ns, config):
    config.setdefault("allowedFields", "u_site,components")
    mcp.call("upsert", {"resource": "system.assemblyconfigs", "namespace": ns,
                        "instance": {"name": ASSET, "assembly": ASSET, "configuration": config}})
    print("configuration:", json.dumps(config))


def run(mcp, ns):
    started = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
    mcp.call("insert", {"resource": "system.testreports", "namespace": ns,
                        "instance": {"name": test_name(TESTS[0]), "testSuiteName": SUITE}})
    deadline = time.time() + 20 * 60
    reports = []
    while time.time() < deadline:
        time.sleep(10)
        reports = mcp.call("select", {"resource": "system.testreports", "namespace": ns,
                                      "qual": {"testSuiteName": SUITE, "startTime": {"$gte": started}},
                                      "props": ["name", "status", "endTime", "failures"]}).get("results", [])
        if len(reports) == len(TESTS) and all(r.get("endTime") for r in reports):
            break
    by_name = {r["name"]: r for r in reports}
    passed = 0
    for proc in TESTS:
        report = by_name.get(test_name(proc))
        if report is None or not report.get("endTime"):
            print(f"  ----  {proc}: no finished report")
            continue
        failures = report.get("failures") or []
        if report.get("status") != "cleaned":
            failures = failures + [{"reason": f"the run ended with status {report.get('status')}"}]
        if failures:
            print(f"  FAIL  {proc}")
            for f in failures:
                print("        " + json.dumps(f.get("reason") or f)[:900])
        else:
            passed += 1
            print(f"  pass  {proc}")
    print(f"{passed}/{len(TESTS)} passed")
    checks = mcp.call("execute", {"resourceId": SERVICE + ".throwChecks", "namespace": ns, "parameters": {}})
    print(f"throw checks: {checks.get('checked', 0) - len(checks.get('failures', []))}/{checks.get('checked', 0)} passed")
    for f in checks.get("failures", []):
        print("        " + f[:900])
    return passed == len(TESTS) and checks.get("passed") is True


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--namespace", required=True)
    ap.add_argument("--load", action="store_true", help="load or refresh the test service, tests and suite")
    ap.add_argument("--config", help="the asset's whole install configuration for this run, as JSON")
    ap.add_argument("--no-run", action="store_true", help="only load or configure")
    ap.add_argument("--keep", action="store_true", help="don't remove the tickets and fixtures afterwards")
    args = ap.parse_args()
    mcp = Mcp(*load_endpoint())
    if args.load:
        load(mcp, args.namespace)
    if args.config:
        configure(mcp, args.namespace, json.loads(args.config))
    ok = True
    if not args.no_run:
        ok = run(mcp, args.namespace)
        if not args.keep:
            removed = mcp.call("execute", {"resourceId": SERVICE + ".cleanup", "namespace": args.namespace, "parameters": {}})
            print("cleanup:", json.dumps(removed))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
