"""Upsert VAIL procedure files to a Vantiq namespace through the MCP endpoint.

Reads each .vail file, derives the procedure id from its `package` and `PROCEDURE` lines,
upserts it with `options.export: true`, and prints only the compile result (vailErrors)
instead of the full parse tree the server returns.

Usage:
    python -I tools/upsert_vail.py [--namespace NS] <file.vail> [<file.vail> ...]
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sync_project import Mcp, load_endpoint, target  # noqa: E402

PACKAGE_RE = re.compile(r"^\s*package\s+([A-Za-z0-9_.]+)", re.MULTILINE)
PROC_RE = re.compile(r"PROCEDURE\s+([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)\s*\(", re.IGNORECASE)


def procedure_id(source):
    pkg = PACKAGE_RE.search(source)
    proc = PROC_RE.search(source)
    if not pkg or not proc:
        raise ValueError("could not find package and PROCEDURE declarations")
    return f"{pkg.group(1)}.{proc.group(1)}.{proc.group(2)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--namespace", default=None, help="default: the target's author namespace")
    ap.add_argument("--target", default=None, help="a name from tools/targets.json")
    args = ap.parse_args()

    url, auth = load_endpoint(args.target)
    args.namespace = args.namespace or target(args.target)["author"]
    mcp = Mcp(url, auth)
    failed = False
    for f in args.files:
        source = pathlib.Path(f).read_text(encoding="utf-8")
        pid = procedure_id(source)
        try:
            res = mcp.call("upsert", {"resource": "procedures", "namespace": args.namespace,
                                      "instance": {"name": pid, "script": source},
                                      "options": {"export": True}})
        except RuntimeError as e:
            print(f"FAIL  {pid}: {e}")
            failed = True
            continue
        errors = (res.get("instance") or {}).get("vailErrors") or []
        if errors:
            failed = failed or any(e.get("severity") == "ERROR" for e in errors)
            print(f"ERRORS {pid}:")
            for e in errors:
                err = e.get("error", {})
                loc = e.get("location") or {}
                print(f"   [{e.get('severity')}] {err.get('message')} at {json.dumps(loc.get('start'))}")
        else:
            print(f"OK    {pid}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
