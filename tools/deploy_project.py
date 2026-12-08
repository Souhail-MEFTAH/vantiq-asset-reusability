"""Load a project folder (export form) from disk into a Vantiq namespace, through the Vantiq MCP endpoint.

The opposite of sync_project.py. It reads the project's own definition, then upserts every member that has
a file on disk, in dependency order, and the project last. Files that aren't project members are left alone:
release tests, evaluation suites and local tools live in the same folder and are loaded by their own runners.

Vantiq's own tool for this job is the CLI (`vantiq import metadata -d <folder>`). Use that if you have it.
This script exists for a workstation that has the MCP connection and no CLI.

Usage:
    python -I tools/deploy_project.py <project folder> --namespace NS [--target dev] [--catalog NAME | --keep-catalogs] [--dry-run] [--project-only]

A project that depends on another assembly names the catalog the dependency comes from, and that name
travels with the published assembly. The loader sets it to the target's catalog, or to --catalog, so a
consumer of your catalog isn't sent to ours. With --keep-catalogs it leaves the names as the files have
them, which is what a project needs when its dependencies come from more than one catalog. Saving such a project in an author namespace that holds the
dependency's source makes the server report io.vantiq.assembly.dependents.install.failed and save anyway
(FINDINGS, R1); the loader checks that the project is there and carries on.

Nothing is deleted: a resource that exists in the namespace and has no file here stays as it is.
The token is read from the MCP configuration and is never printed.
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sync_project import Mcp, load_endpoint, parse_ref, folder_for, target  # noqa: E402

# Members are loaded in this order; anything not listed goes after these and before the project.
ORDER = ["types", "topics", "sources", "system.llms", "system.semanticindexes", "services", "procedures",
         "system.genaiflows", "rules", "collaborationtypes", "system.eventgenerators", "system.clients", "documents"]
# Project files name a few resources without the prefix the server's tools need.
ALIASES = {"eventgenerators": "system.eventgenerators", "semanticindexes": "system.semanticindexes",
           "genaiflows": "system.genaiflows", "llms": "system.llms", "clients": "system.clients"}
RULE_RE = re.compile(r"^\s*RULE\s+([A-Za-z0-9_.]+)", re.MULTILINE)
PACKAGE_RE = re.compile(r"^\s*package\s+([A-Za-z0-9_.]+)", re.MULTILINE)


def member_file(root, resource, rid):
    """The file a member was exported to, or None when it has none (generated members, for example)."""
    folder = root / folder_for(resource)
    if resource == "documents":
        path = folder / rid
        return path if path.is_file() else None
    if resource == "procedures":
        # com.acme.Svc.proc -> procedures/com/acme/Svc_proc.vail
        pkg_service, proc = rid.rsplit(".", 1)
        path = folder / (pkg_service.replace(".", "/") + "_" + proc + ".vail")
        return path if path.is_file() else None
    for suffix in (".json", ".vail"):
        path = folder / (rid.replace(".", "/") + suffix)
        if path.is_file():
            return path
    # File names don't always follow from the id (GenAI flows and topics, for example): look inside.
    for path in sorted(folder.rglob("*.json")) if folder.is_dir() else []:
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if not isinstance(body, dict):
            continue
        names = {body.get("name")}
        if body.get("serviceName"):
            names.add(f"{body['serviceName']}:{body.get('name')}")
        if rid in names:
            return path
    return None


def instance_for(resource, rid, path):
    if resource == "procedures":
        return {"name": rid, "script": path.read_text(encoding="utf-8")}
    if resource == "rules":
        return {"name": rid, "ruleText": path.read_text(encoding="utf-8")}
    if resource == "documents":
        meta_path = pathlib.Path(str(path) + "._vqmeta")
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
        inst = {k: v for k, v in meta.items() if k not in ("content", "contentSize")}
        inst.update({"name": rid, "fileType": meta.get("fileType") or "text/plain",
                     "content": path.read_text(encoding="utf-8")})
        return inst
    return json.loads(path.read_text(encoding="utf-8"))


def vail_errors(result):
    errors = (result.get("instance") or {}).get("vailErrors") or []
    return [e for e in errors if e.get("severity") == "ERROR"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--namespace", required=True)
    ap.add_argument("--target", default=None, help="a name from tools/targets.json; default is ACCEL_TARGET or test")
    ap.add_argument("--catalog", default=None, help="the catalog dependencies are installed from; default: the target's")
    ap.add_argument("--keep-catalogs", action="store_true",
                    help="leave each dependency on the catalog its project file names")
    ap.add_argument("--dry-run", action="store_true", help="list what would be loaded and stop")
    ap.add_argument("--project-only", action="store_true", help="save the project definition again, not its members")
    args = ap.parse_args()

    root = pathlib.Path(args.folder).resolve()
    if not (root / ".vqformat").is_file():
        sys.exit(f"{root} has no .vqformat marker: it isn't a project folder in the current on-disk format")
    project = json.loads((root / "projects" / (root.name + ".json")).read_text(encoding="utf-8"))

    plan, no_file = [], []
    for member in project.get("resources", []):
        resource, rid = parse_ref(member["resourceReference"])
        resource = ALIASES.get(resource, resource)
        if resource == "topics" and not rid.startswith("/"):
            # A topic's name starts with a slash, so the server writes its reference as /topics//<name>.
            rid = "/" + rid
            member["resourceReference"] = "/topics/" + rid
        path = member_file(root, resource, rid)
        if path is None:
            no_file.append(member["resourceReference"] + (" (generated)" if member.get("isGenerated") else ""))
        else:
            plan.append((resource, rid, path))
    rank = {r: i for i, r in enumerate(ORDER)}
    plan.sort(key=lambda p: (rank.get(p[0], len(ORDER)), p[1]))

    if args.catalog and args.keep_catalogs:
        sys.exit("--catalog and --keep-catalogs can't be used together")
    catalog = args.catalog or target(args.target)["catalog"]
    for dep in project.get("dependentAssemblies") or []:
        if isinstance(dep, dict) and dep.get("catalog") != catalog and not args.keep_catalogs:
            print(f"  dependency {dep.get('name')}: catalog {dep.get('catalog')} -> {catalog}")
            dep["catalog"] = catalog

    print(f"{root.name} -> {args.namespace}: {len(plan)} members to load, {len(no_file)} without a file")
    for ref in no_file:
        print("  no file:", ref)
    if args.dry_run:
        for resource, rid, path in plan:
            print(" ", resource, rid)
        return

    mcp = Mcp(*load_endpoint(args.target))
    failed, with_errors = [], []

    def save(resource, rid, path):
        try:
            res = mcp.call("upsert", {"resource": resource, "namespace": args.namespace,
                                      "instance": instance_for(resource, rid, path), "options": {"export": True}})
        except RuntimeError as e:
            return "FAIL", str(e)[:400]
        errors = vail_errors(res) if isinstance(res, dict) else []
        if errors:
            return "ERRORS", "; ".join((e.get("error") or {}).get("message", "?") for e in errors)[:400]
        return "OK", ""

    for resource, rid, path in ([] if args.project_only else plan):
        status, detail = save(resource, rid, path)
        if status == "FAIL":
            failed.append((resource, rid, path))
            print(f"FAIL   {resource} {rid}: {detail}")
        elif status == "ERRORS":
            with_errors.append((resource, rid, path))

    # A procedure or rule saved before something it calls compiles with errors. Save those again, once.
    for group, label in ((failed, "FAIL"), (with_errors, "ERRORS")):
        for resource, rid, path in list(group):
            status, detail = save(resource, rid, path)
            if status == "OK":
                group.remove((resource, rid, path))
            else:
                print(f"{label:6} {resource} {rid} (second save): {detail}")

    if failed:
        sys.exit(f"{len(failed)} members could not be saved; the project was not saved")
    try:
        mcp.call("upsert", {"resource": "system.projects", "namespace": args.namespace, "instance": project,
                            "options": {"export": True}})
    except RuntimeError as e:
        if "io.vantiq.assembly.dependents.install.failed" not in str(e):
            sys.exit(f"project: {str(e)[:400]}")
        saved = mcp.call("select", {"resource": "system.projects", "namespace": args.namespace,
                                    "qual": {"name": project["name"]}, "props": ["name", "dependentAssemblies"]})["results"]
        if not saved or saved[0].get("dependentAssemblies") != project.get("dependentAssemblies"):
            sys.exit(f"project: {str(e)[:400]}")
        print("  the server didn't install the dependency here (expected where its source lives); the project is saved")
    services = [rid for resource, rid, _ in plan if resource == "services"]
    broken = []
    if services:
        rows = mcp.call("select", {"resource": "system.services", "namespace": args.namespace,
                                   "qual": {"name": {"$in": services}}, "props": ["name", "vailErrors"]})["results"]
        broken = [r["name"] for r in rows if r.get("vailErrors")]
    print(f"loaded {0 if args.project_only else len(plan)} members and the project; compile errors left: {len(with_errors)} members, "
          f"{len(broken)} services {broken if broken else ''}")
    sys.exit(1 if with_errors or broken else 0)


if __name__ == "__main__":
    main()
