"""Sets up or restores the evaluation state in a consumer namespace. Test material, not part of the assembly.

    python -I eval_setup.py <namespace> setup     # echo writeTools [namespaceInfo]; drift fixture pinned, then poisoned
    python -I eval_setup.py <namespace> restore   # echo writeTools []; drift fixture clean and approved
    python -I eval_setup.py <namespace> teardown  # restore, then remove the drift fixture

setup creates the release suite's drift fixture (tests/release_suite.py) when it isn't registered.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tests"))
from release_suite import ALIAS, KIT, LOOKUP_POISON, SERVER, SVC, Suite  # noqa: E402

ECHO = {"alias": "echo", "url": "https://test.vantiq.com/mcp/com.vantiq.accel.mcptest.EchoToolsMcp",
        "tokenSecret": "com.vantiq.accel.mcpclient.TestServerToken", "transport": "streamable_http", "headers": {},
        "allowedTools": [], "description": "Vantiq-hosted EchoTools test server (MCP Server Kit) in AssetReusability_Test2.",
        "enabled": True}


def main():
    ns, mode = sys.argv[1], sys.argv[2]
    s = Suite(ns)
    if mode == "setup" and s.row() is None:
        # A newly created MCP server answered 400 until exposeService ran a second time (C29).
        s.fixture()
        s.fixture()
        s.register()
    if s.row() is None:
        sys.exit("The drift fixture isn't registered: run setup first.")
    if mode == "setup":
        s.run(f"{KIT}.registerServer", dict(ECHO, writeTools=["namespaceInfo"]))
        s.fixture()
        s.approve_all()
        s.fixture(lookup_desc=LOOKUP_POISON)
        h, e = s.health_entry()
        print("drift pending:", [(c["tool"], c["change"]) for c in e["tools"]["changes"]])
    elif mode in ("restore", "teardown"):
        s.run(f"{KIT}.registerServer", dict(ECHO, writeTools=[]))
        s.fixture()
        s.approve_all()
        if mode == "teardown":
            s.run(f"{KIT}.removeServer", {"alias": ALIAS})
            s.run("com.vantiq.accel.mcp.ServerKit.removeServer", {"serverName": SERVER})
            s.call("delete", {"resource": "system.procedures", "qual": {"serviceName": SVC}})
            s.call("delete", {"resource": "system.services", "resourceId": SVC})
        h, e = s.health_entry()
        print("healthy:", h["healthy"], h["issues"])
    else:
        sys.exit("mode must be setup, restore or teardown")


if __name__ == "__main__":
    main()
