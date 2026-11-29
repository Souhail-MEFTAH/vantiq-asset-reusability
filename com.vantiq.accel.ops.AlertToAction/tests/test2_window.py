"""Runs Alert-to-Action's release checks in AssetReusability_Test2. Take the lock (.locks/test2-install)
yourself first, in a separate step; this script refuses to run without it.

Usage: python -I tests/test2_window.py install | eval | release [suite ...] | final

install  installs the catalog's current version with {demoMode: true} and prints healthCheck.
eval     runs eval/run_eval.py --prepare, the four evaluation suites, then --cleanup (no hub change).
release  the hub window, following the coordinator's protocol: records the hub's configuration and the
         pending approvals in the lock's owner.txt, sets the hub's testMode by name, checks there is one
         hub configuration, runs the demo-mode suites, then demo_off with demoMode false, restores the hub's
         exact configuration and compares it field by field, confirms the hub's healthCheck, and runs
         demo_offline with demoMode true. Naming suites runs only those in the same window.
final    sets Alert-to-Action's final Test2 configuration and prints healthCheck.
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ASSET = HERE.parent
WORKSPACE = ASSET.parent
sys.path.insert(0, str(WORKSPACE / "tools"))
from sync_project import Mcp, load_endpoint  # noqa: E402

NS = "AssetReusability_Test2"
LOCK = WORKSPACE / ".locks" / "test2-install"
OWNER = LOCK / "owner.txt"
HUB = "com.vantiq.accel.notify.Hub"
OPS = "com.vantiq.accel.ops.AlertToAction"
DEMO_SUITES = ["release_rules", "release_invalid", "release_happy", "release_reject", "release_repeat", "release_threshold",
               "release_rising", "release_label", "release_injection", "release_pii", "release_hub_down", "release_itsm_down",
               "release_escalation", "release_escalation_approve", "release_escalation_cancel", "release_resolved",
               "release_stop_limit", "release_opening_race", "release_triage_health", "release_pack_guards",
               "release_pack_triage", "release_screen"]
# Suites for the app approval path: they need Reliable outbound delivery 0.3.0 (the app channel).
APP_SUITES = ["release_app_approval", "release_app_repeat", "release_app_escalation", "release_app_escalation_expire"]
EMAIL_DEMO = {"demoMode": True, "demoApprovalChannel": "email"}
APP_DEMO = {"demoMode": True}
FINAL_CONFIG = {"approver": "approver@example.com", "escalationApprover": "supervisor@example.com",
                "technicians": ["technician@example.com"]}


def log(*parts):
    print(*parts, flush=True)


def note(line):
    with OWNER.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    log("owner.txt:", line)


def hub_configs(mcp):
    return mcp.call("select", {"resource": "system.assemblyconfigs", "namespace": NS, "qual": {"name": HUB},
                               "props": ["name", "configuration", "ars_version"]})["results"]


def set_config(mcp, name, configuration):
    mcp.call("upsert", {"resource": "system.assemblyconfigs", "namespace": NS,
                        "instance": {"name": name, "assembly": name, "configuration": configuration}})
    log("config", name, "=", json.dumps(configuration))


def suites(names):
    cmd = [sys.executable, "-I", "-u", str(HERE / "run_release_suite.py"), NS] + names
    subprocess.run(cmd, check=False)


def main():
    phase = sys.argv[1]
    if not OWNER.exists() or "AlertToAction" not in OWNER.read_text(encoding="utf-8"):
        sys.exit("The Test2 lock isn't held by Alert-to-Action: take it first.")
    mcp = Mcp(*load_endpoint())
    if phase == "install":
        res = mcp.call("execute", {"resourceId": "Subscriber.installAssembly", "namespace": NS,
                                   "parameters": {"assemblyName": OPS, "catalogName": "AssetReusability_Catalog",
                                                  "configuration": {"demoMode": True}}})
        log("install:", json.dumps(res)[:400])
        log("healthCheck:", json.dumps(mcp.call("execute", {"resourceId": OPS + ".healthCheck", "namespace": NS, "parameters": {}}))[:3000])
    elif phase == "eval":
        cmd = [sys.executable, "-I", "-u", str(ASSET / "eval" / "run_eval.py"), NS, "--prepare",
               "alerttoaction_builtin_schema", "alerttoaction_builtin_judge", "alerttoaction_heldout_schema",
               "alerttoaction_heldout_judge", "--cleanup"]
        subprocess.run(cmd, check=False)
    elif phase == "release":
        before = hub_configs(mcp)
        assert len(before) == 1, before
        original = before[0]["configuration"]
        note("Hub Test2 configuration before the switch: " + json.dumps(original, sort_keys=True) + " ars_version " + str(before[0].get("ars_version")))
        pending = mcp.call("execute", {"resourceId": HUB + ".listApprovals", "namespace": NS, "parameters": {"status": "pending", "limit": 100}})
        note("Pending hub approvals before the switch: " + json.dumps([p.get("approvalId") for p in pending]))
        switched = dict(original)
        switched["testMode"] = True
        try:
            set_config(mcp, HUB, switched)
            assert len(hub_configs(mcp)) == 1, "a second hub configuration appeared"
            note("Hub testMode switched on for the release suites")
            set_config(mcp, OPS, EMAIL_DEMO)
            suites(["--load"] + (sys.argv[2:] or DEMO_SUITES))
            hub_now = mcp.call("execute", {"resourceId": HUB + ".healthCheck", "namespace": NS, "parameters": {}})
            app_ready = "app" in (hub_now.get("approvalChannels") or [])
            if not sys.argv[2:] and app_ready:
                set_config(mcp, OPS, APP_DEMO)
                suites(APP_SUITES)
            elif not sys.argv[2:]:
                log("app suites skipped: the installed Reliable outbound delivery has no app channel")
            if not sys.argv[2:]:
                set_config(mcp, OPS, {"demoMode": False, "approver": "approver@example.com", "escalateAfterSeconds": 60})
                suites(["release_demo_off"])
        finally:
            # Restored whatever happened above, so the hub never stays in testMode after this window.
            set_config(mcp, HUB, original)
        after = hub_configs(mcp)
        assert len(after) == 1, after
        restored = after[0]["configuration"]
        same = restored == original
        note("Hub Test2 configuration after restore: " + json.dumps(restored, sort_keys=True) + (" (identical, field by field)" if same else " (DIFFERENT)"))
        health = mcp.call("execute", {"resourceId": HUB + ".healthCheck", "namespace": NS, "parameters": {}})
        note("Hub healthCheck after restore: healthy " + str(health.get("healthy")) + ", testMode " + str(health.get("testMode")))
        set_config(mcp, OPS, EMAIL_DEMO)
        if not sys.argv[2:]:
            suites(["release_demo_offline"])
            if "app" in (health.get("approvalChannels") or []):
                set_config(mcp, OPS, APP_DEMO)
                suites(["release_app_offline"])
    elif phase == "final":
        set_config(mcp, OPS, FINAL_CONFIG)
        log("healthCheck:", json.dumps(mcp.call("execute", {"resourceId": OPS + ".healthCheck", "namespace": NS, "parameters": {}})))


if __name__ == "__main__":
    main()
