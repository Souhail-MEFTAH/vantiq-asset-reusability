"""Upsert a text document from a project folder to a Vantiq namespace through the MCP endpoint.

The document name is the file's path under the project's `documents/` folder, so
`<project>/documents/com/acme/README.md` becomes the document `com/acme/README.md`.
The `._vqmeta` sidecar is written from the server's export form.

Usage:
    python -I tools/upsert_document.py [--namespace NS] <project>/documents/<name> [...]
"""
import argparse
import json
import mimetypes
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sync_project import Mcp, load_endpoint, target  # noqa: E402

TEXT_TYPES = {".md": "text/markdown", ".txt": "text/plain", ".json": "application/json",
              ".html": "text/html", ".csv": "text/csv", ".yaml": "text/yaml", ".yml": "text/yaml"}


def document_name(path):
    parts = path.resolve().parts
    if "documents" not in parts:
        raise ValueError(f"{path} is not under a documents/ folder")
    i = len(parts) - 1 - parts[::-1].index("documents")
    return "/".join(parts[i + 1:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--namespace", default=None, help="default: the target's author namespace")
    ap.add_argument("--target", default=None, help="a name from tools/targets.json")
    args = ap.parse_args()

    url, auth = load_endpoint(args.target)
    args.namespace = args.namespace or target(args.target)["author"]
    mcp = Mcp(url, auth)
    for f in args.files:
        path = pathlib.Path(f)
        name = document_name(path)
        file_type = TEXT_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "text/plain"
        res = mcp.call("upsert", {"resource": "documents", "namespace": args.namespace,
                                  "instance": {"name": name, "fileType": file_type,
                                               "content": path.read_text(encoding="utf-8")},
                                  "options": {"export": True}})
        for env in res.get("files") or []:
            if env["file"].endswith("._vqmeta"):
                pathlib.Path(str(path) + "._vqmeta").write_text(
                    json.dumps(env["content"], indent=2) + "\n", encoding="utf-8")
        size = (res.get("instance") or {}).get("contentSize")
        print(f"OK    {name} ({file_type}, {size} bytes)")


if __name__ == "__main__":
    main()
