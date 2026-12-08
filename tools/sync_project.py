"""Sync a Vantiq project (assembly) to disk in export form, through the Vantiq MCP endpoint.

This is a stand-in for the `snapshot` tool, whose ZIP download returned 404 on
test.vantiq.com 1.45.0-SNAPSHOT. It reads the project's `resources` array, asks the
server for each member's export form (`select` with `options.export: true`), and writes
the files under <workspace>/<project name>/ along with the `.vqformat` marker.

Usage:
    python tools/sync_project.py <project name> [--namespace NS] [--extra resource=qualJSON ...]

The token is read from .mcp.json next to this folder and is never printed.
"""
import argparse
import base64
import json
import os
import pathlib
import re
import sys
import urllib.request

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
MCP_CONFIG = WORKSPACE / ".mcp.json"
TARGETS = pathlib.Path(__file__).resolve().parent / "targets.json"


def target(name=None):
    """One entry of tools/targets.json: a server and the namespaces the program uses on it.

    The name comes from the argument, then the ACCEL_TARGET environment variable, then the file's default.
    """
    data = json.loads(TARGETS.read_text(encoding="utf-8"))
    name = name or os.environ.get("ACCEL_TARGET") or data["default"]
    if name not in data["targets"]:
        sys.exit(f"unknown target {name!r}; tools/targets.json has {sorted(data['targets'])}")
    return dict(data["targets"][name], name=name)


def load_endpoint(name=None):
    """The MCP URL and Authorization header for a target. The header is returned, never printed.

    The connection is the entry of this folder's .mcp.json that the target names in `mcpServer`. Until that
    entry exists, ACCEL_MCP_CONFIG can point at another MCP configuration file that has a connection to the
    same server; its `vantiq` entry is used, after a check that it really is that server.
    """
    tgt = target(name)
    servers = json.loads(MCP_CONFIG.read_text(encoding="utf-8")).get("mcpServers", {}) if MCP_CONFIG.is_file() else {}
    cfg = servers.get(tgt["mcpServer"])
    if cfg is None and os.environ.get("ACCEL_MCP_CONFIG"):
        other = json.loads(pathlib.Path(os.environ["ACCEL_MCP_CONFIG"]).read_text(encoding="utf-8"))
        cfg = other.get("mcpServers", {}).get("vantiq")
    if cfg is None:
        sys.exit(f"no MCP connection for target {tgt['name']}: add a server named {tgt['mcpServer']!r} to .mcp.json")
    if not cfg["url"].startswith(tgt["server"] + "/"):
        sys.exit(f"the MCP connection for target {tgt['name']} points at another server than {tgt['server']}")
    return cfg["url"], cfg["headers"]["Authorization"]


class Mcp:
    def __init__(self, url, auth):
        self.url, self.auth, self.session, self.next_id = url, auth, None, 1
        self._post({"jsonrpc": "2.0", "id": self._id(), "method": "initialize",
                    "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "accel-sync", "version": "0.1"}}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, expect_body=False)

    def _id(self):
        self.next_id += 1
        return self.next_id

    def _post(self, payload, expect_body=True):
        headers = {"Authorization": self.auth, "Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(), headers=headers)
        with urllib.request.urlopen(req) as resp:
            self.session = resp.headers.get("Mcp-Session-Id") or self.session
            body = resp.read().decode("utf-8")
        if not expect_body or not body.strip():
            return None
        if body.lstrip().startswith("event:") or body.lstrip().startswith("data:"):
            body = "\n".join(l[5:].strip() for l in body.splitlines() if l.startswith("data:"))
        return json.loads(body)

    def call(self, tool, arguments):
        msg = self._post({"jsonrpc": "2.0", "id": self._id(), "method": "tools/call",
                          "params": {"name": tool, "arguments": arguments}})
        if "error" in msg:
            raise RuntimeError(f"{tool}: {msg['error']}")
        result = msg["result"]
        text = result["content"][0]["text"]
        if result.get("isError"):
            raise RuntimeError(f"{tool}: {text}")
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text


def parse_ref(ref):
    """'/system.llms/a.b.C' -> ('system.llms', 'a.b.C'); documents keep their slashes."""
    m = re.match(r"^/([^/]+)/(.+)$", ref)
    if not m:
        raise ValueError(f"bad resourceReference {ref}")
    # Projects list a few resources without the system. prefix that select needs.
    resource = m.group(1)
    if resource in ("eventgenerators", "semanticindexes"):
        resource = "system." + resource
    return resource, m.group(2)


def folder_for(resource):
    return resource.split(".", 1)[1] if resource.startswith("system.") else resource


def qual_for(resource, rid):
    # Procedures take the full id in `name`; everything else is keyed by name.
    return {"name": rid}


def write_envelopes(mcp, ns, root, resource, envelopes, written):
    folder = folder_for(resource)
    for env in envelopes:
        path = root / folder / env["file"]
        path.parent.mkdir(parents=True, exist_ok=True)
        if "contentLocation" in env:
            # readDocument returns the body base64-encoded; write the decoded bytes.
            body = mcp.call("readDocument", {"resourceId": env["file"], "namespace": ns})
            path.write_bytes(base64.b64decode(body))
        elif isinstance(env["content"], str):
            path.write_text(env["content"], encoding="utf-8")
        else:
            path.write_text(json.dumps(env["content"], indent=2) + "\n", encoding="utf-8")
        written.append(path.relative_to(WORKSPACE).as_posix())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--namespace", default=None, help="default: the target's author namespace")
    ap.add_argument("--target", default=None, help="a name from tools/targets.json")
    ap.add_argument("--extra", action="append", default=[],
                    help="extra non-member resource to write into the project dir, as resource=name")
    args = ap.parse_args()

    url, auth = load_endpoint(args.target)
    mcp = Mcp(url, auth)
    ns = args.namespace or target(args.target)["author"]
    root = WORKSPACE / args.project
    root.mkdir(exist_ok=True)
    (root / ".vqformat").write_text('{ "formatVersion": 1 }\n', encoding="utf-8")

    written, missing = [], []
    proj = mcp.call("select", {"resource": "system.projects", "qual": {"name": args.project},
                               "options": {"export": True}, "namespace": ns})
    if not proj["results"]:
        sys.exit(f"project {args.project} not found in {ns}")
    write_envelopes(mcp, ns, root, "system.projects", proj["results"], written)
    project_def = proj["results"][0]["content"]

    # Generated members (for example a service's .js client document) are rebuilt by the
    # server, so they keep their project entry but get no workspace file.
    members = project_def.get("resources", [])
    skipped = [r["resourceReference"] for r in members if r.get("isGenerated")]
    targets = [parse_ref(r["resourceReference"]) for r in members if not r.get("isGenerated")]
    targets += [tuple(e.split("=", 1)) for e in args.extra]
    for resource, rid in targets:
        res = mcp.call("select", {"resource": resource, "qual": qual_for(resource, rid),
                                  "options": {"export": True}, "namespace": ns})
        if res["results"]:
            write_envelopes(mcp, ns, root, resource, res["results"], written)
        else:
            missing.append(f"/{resource}/{rid}")

    print(json.dumps({"projectDir": root.relative_to(WORKSPACE).as_posix(),
                      "written": written, "skippedGenerated": skipped, "missing": missing}, indent=2))


if __name__ == "__main__":
    main()
