"""Fork one or more asset folders under your own package root.

Copies each project folder and renames its package, in file contents, file paths and the project's own
name, so the copy can live next to the original in one namespace and in one catalog:

    com.vantiq.accel.notify.Hub  ->  com.acme.accel.notify.Hub

Only the folders you name are renamed. An asset you fork still depends on the Vantiq assets it used
before, by their original names, unless you fork those in the same run. A dependency also names the
catalog it is installed from: pass --catalog with your catalog's name if you publish the dependencies
there, or leave it out to keep installing them from Vantiq's catalog.

Usage:
    python -I tools/rename_package.py --to com.acme.accel --out ../acme-assets [--catalog NAME] <asset folder> [...]

The copy leaves out what belongs to the original's history: NOTES.md, the verifications in asset.json,
evaluation runs and proof files. It starts a new NOTES.md, and sets the copy's stage back to Development
and its label to Not listed, because the copy has passed none of the gates. Load a copy with the Vantiq CLI (`vantiq import metadata -d <folder>`) or
with tools/deploy_project.py, then publish it to your own catalog.
"""
import argparse
import json
import pathlib
import re
import shutil
import sys

FROM_ROOT = "com.vantiq.accel"
SKIP_NAMES = {"NOTES.md", "__pycache__", "RETIRED.md"}
SKIP_DIRS = {("eval", "runs"), ("eval", "proof")}
TEXT_SUFFIXES = {".json", ".vail", ".md", ".txt", ".py", ".yaml", ".yml", ".html", ".csv", ".js", "._vqmeta", ".vqformat"}
ROOT_RE = re.compile(r"^[a-z][a-z0-9]*(\.[a-z][a-z0-9]*)+$")


def domain_of(folder_name):
    """com.vantiq.accel.notify.Hub -> notify"""
    if not folder_name.startswith(FROM_ROOT + "."):
        sys.exit(f"{folder_name}: not a {FROM_ROOT} asset folder")
    rest = folder_name[len(FROM_ROOT) + 1:].split(".")
    if len(rest) < 2:
        sys.exit(f"{folder_name}: expected {FROM_ROOT}.<domain>.<AssetName>")
    return rest[0]


def rewriter(domains, to_root):
    """Rewrites the dotted and the path form of each forked package, and nothing else."""
    alt = "|".join(sorted(map(re.escape, domains), key=len, reverse=True))
    dotted = re.compile(r"\b" + re.escape(FROM_ROOT) + r"\.(" + alt + r")\b")
    slashed = re.compile(r"\b" + re.escape(FROM_ROOT.replace(".", "/")) + r"/(" + alt + r")\b")
    to_path = to_root.replace(".", "/")

    def apply(text):
        text = dotted.sub(lambda m: f"{to_root}.{m.group(1)}", text)
        return slashed.sub(lambda m: f"{to_path}/{m.group(1)}", text)
    return apply


def is_text(path):
    return path.suffix in TEXT_SUFFIXES or path.name.endswith("._vqmeta") or path.name == ".vqformat"


def fork(source, out, apply, catalog):
    target = out / apply(source.name)
    if target.exists():
        sys.exit(f"{target} already exists: choose an empty --out or remove it first")
    counts = {"files": 0, "rewritten": 0, "binary": 0}
    forked = notes = None
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if any(part in SKIP_NAMES for part in rel.parts) or any(rel.parts[:2] == d for d in SKIP_DIRS):
            continue
        if path.is_dir():
            continue
        dest = target / pathlib.Path(apply(rel.as_posix()))
        dest.parent.mkdir(parents=True, exist_ok=True)
        counts["files"] += 1
        if not is_text(path):
            shutil.copyfile(path, dest)
            counts["binary"] += 1
            continue
        text = path.read_text(encoding="utf-8")
        new = apply(text)
        if rel.as_posix() == "asset.json":
            meta = json.loads(new)
            meta["verifications"] = []
            meta["owner"] = meta["backup"] = None
            meta["badges"] = []
            meta["stage"], meta["supportLabel"] = "Development", "Not listed"
            meta["forkedFrom"] = {"name": source.name, "version": meta.get("version")}
            forked = meta["forkedFrom"]
            notes = meta.get("notes")
            new = json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
        elif rel.parts[0] == "projects" and catalog:
            project = json.loads(new)
            for dep in project.get("dependentAssemblies") or []:
                # Only a dependency forked in this run moves to the new catalog. One left under its
                # original name is still published where it was.
                if isinstance(dep, dict) and not str(dep.get("name", "")).startswith(FROM_ROOT + "."):
                    dep["catalog"] = catalog
            new = json.dumps(project, indent=2, ensure_ascii=False) + "\n"
        counts["rewritten"] += new != text
        dest.write_bytes(new.encode("utf-8"))
    if forked and notes and not (target / notes).exists():
        # asset.json names a notes file and check_assets.py expects it: start an empty one for the new owner.
        lines = [
            f"# {target.name}: notes",
            "",
            f"Copied from `{forked['name']}` {forked['version']}.",
            "",
            "Keep the build log, test results and findings here. Before the asset is listed, `tools/check_assets.py`",
            "looks in this file for a `## Security review` section (authoring standards, section 14).",
            "",
        ]
        (target / notes).write_bytes("\n".join(lines).encode("utf-8"))
    return target, counts


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folders", nargs="+", help="asset folders to fork")
    ap.add_argument("--to", required=True, help="your package root, for example com.acme.accel")
    ap.add_argument("--out", required=True, help="the directory the copies are written to")
    ap.add_argument("--catalog", default=None,
                    help="your catalog's name: dependencies forked in the same run are installed from it")
    args = ap.parse_args()

    if not ROOT_RE.match(args.to):
        sys.exit("--to must be a lower-case dotted package root, for example com.acme.accel")
    if args.to == FROM_ROOT or args.to.startswith(FROM_ROOT + ".") or args.to.startswith("io.vantiq"):
        sys.exit(f"--to can't be {FROM_ROOT} or io.vantiq: those roots are Vantiq's")
    sources = [pathlib.Path(f).resolve() for f in args.folders]
    for s in sources:
        if not (s / ".vqformat").is_file():
            sys.exit(f"{s} has no .vqformat marker: it isn't a project folder")
    domains = {domain_of(s.name) for s in sources}
    apply = rewriter(domains, args.to)
    out = pathlib.Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    for s in sources:
        target, counts = fork(s, out, apply, args.catalog)
        project = json.loads((target / "projects" / (target.name + ".json")).read_text(encoding="utf-8"))
        kept = sorted(f"{d.get('name')} from {d.get('catalog')}" if isinstance(d, dict) else str(d)
                      for d in project.get("dependentAssemblies") or [])
        left = [p.relative_to(target).as_posix() for p in target.rglob("*")
                if p.is_file() and is_text(p) and p.name not in ("asset.json", "NOTES.md") and apply(p.read_text(encoding="utf-8")) != p.read_text(encoding="utf-8")]
        print(f"{s.name} -> {target}")
        print(f"  {counts['files']} files, {counts['rewritten']} rewritten, {counts['binary']} copied as binary")
        print(f"  depends on: {kept if kept else 'nothing'}")
        if left:
            print(f"  WARNING: the old package name is still in {left[:5]}")
    print("Load each copy into your namespace, run its healthCheck, then publish it to your own catalog.")


if __name__ == "__main__":
    main()
