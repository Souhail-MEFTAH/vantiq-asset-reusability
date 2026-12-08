"""Build the partner kit: one zip a partner can unpack and work from.

The kit holds the partner guides, the active assets' source and documents, the reference architecture,
the recipes, the standards, the platform findings and the scripts the guides use. It leaves out the
program's internal pages (status, plans, research, product reports), each asset's build notes and
evaluation runs, retired assets and test fixtures.

Only files committed to git can go in, so a local credential file can't be picked up by accident. The
script stops if the working tree has uncommitted changes, unless --allow-dirty is given.

Usage:
    python -I tools/build_partner_kit.py [--out dist] [--allow-dirty]

A project file in the repository names the catalog on our build server for its dependencies. The kit's
copy names the catalog partners join, the one tools/targets.json gives for the dev target.

It prints what went in. A relative link in the kit's Markdown that points at a file the kit doesn't hold
is written into the kit as plain text, so nobody follows it to nothing, and each one is listed.
"""
import argparse
import datetime
import json
import pathlib
import re
import subprocess
import sys
import zipfile

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
TOP_LEVEL = ("partners/", "architectures/", "recipes/", "standards/")
FILES = ("docs/FINDINGS-1.45.md",)
TOOLS = ("sync_project.py", "deploy_project.py", "rename_package.py", "catalog_admin.py", "check_assets.py",
         "check_agents_md.py", "upsert_vail.py", "upsert_document.py", "targets.json", "via_uris.txt")
# Inside an asset folder: the program's own history, not the partner's.
ASSET_SKIP = re.compile(r"^(NOTES\.md|RETIRED\.md|eval/runs/|eval/proof/)")
NEVER = re.compile(r"(^|/)(\.mcp\.json|\.locks/|verification/)|\.token\.json$")
PROJECT = re.compile(r"^com\.vantiq\.accel\.[^/]+/projects/[^/]+\.json$")
LINK = re.compile(r"\[([^\]]*)\]\(([^)#\s]+)(#[^)]*)?\)")


def git(*args):
    return subprocess.run(["git", *args], cwd=WORKSPACE, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def active_assets(tracked):
    names = sorted({p.split("/")[0] for p in tracked if p.startswith("com.vantiq.accel.") and p.endswith("/asset.json")})
    retired = {p.split("/")[0] for p in tracked if p.endswith("/RETIRED.md")}
    return [n for n in names if n not in retired]


def resolve(base, href):
    """The kit path a relative link points at."""
    parts = []
    for part in (base / href.replace("%20", " ")).parts:
        if part == "..":
            if parts:
                parts.pop()
        elif part != ".":
            parts.append(part)
    return "/".join(parts)


def unlink_outside(path, text, inside, dangling):
    """Markdown with every link to a file outside the kit replaced by its text."""
    base = pathlib.PurePosixPath(path).parent

    def swap(m):
        href = m.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:", href):
            return m.group(0)
        resolved = resolve(base, href)
        if resolved in inside or any(q.startswith(resolved.rstrip("/") + "/") for q in inside):
            return m.group(0)
        dangling.append((path, href))
        return m.group(1)

    return LINK.sub(swap, text)


def with_partner_catalog(raw, catalog):
    """A project file's bytes with every dependency pointed at the catalog partners join."""
    project = json.loads(raw.decode("utf-8"))
    deps = [d for d in project.get("dependentAssemblies") or [] if isinstance(d, dict) and d.get("catalog") != catalog]
    if not deps:
        return raw
    for d in deps:
        d["catalog"] = catalog
    return (json.dumps(project, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="dist", help="the folder the zip is written to (default dist/)")
    ap.add_argument("--allow-dirty", action="store_true", help="build from a working tree with uncommitted changes")
    args = ap.parse_args()

    dirty = git("status", "--porcelain").strip()
    if dirty and not args.allow_dirty:
        sys.exit("uncommitted changes: commit them first, or pass --allow-dirty\n" + dirty)
    tracked = [p for p in git("ls-files").splitlines() if p]
    assets = active_assets(tracked)

    chosen = []
    for p in tracked:
        if NEVER.search(p):
            continue
        top = p.split("/")[0]
        if p.startswith(TOP_LEVEL) or p in FILES:
            chosen.append(p)
        elif top in assets and not ASSET_SKIP.match(p[len(top) + 1:]):
            chosen.append(p)
        elif top == "tools" and p[len("tools/"):] in TOOLS:
            chosen.append(p)

    commit = git("rev-parse", "--short", "HEAD").strip()
    today = datetime.date.today().isoformat()
    rows = []
    for name in assets:
        meta = json.loads((WORKSPACE / name / "asset.json").read_text(encoding="utf-8"))
        rows.append(f"| {meta['title']} | `{name}` | {meta['version']} |")
    front = "\n".join([
        "# Vantiq accelerators: partner kit",
        "",
        f"Built on {today} from revision `{commit}`" + (" with uncommitted changes" if dirty else "") + ".",
        "",
        "Start with [partners/README.md](partners/README.md).",
        "",
        "| Asset | Assembly | Version |",
        "|---|---|---|",
        *rows,
        "",
    ])

    out = WORKSPACE / args.out
    out.mkdir(exist_ok=True)
    root = f"vantiq-accelerators-partner-kit-{today}"
    target = out / (root + ".zip")
    catalog = json.loads((WORKSPACE / "tools" / "targets.json").read_text(encoding="utf-8"))["targets"]["dev"]["catalog"]
    inside = set(chosen) | {"README.md"}
    dangling = []
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{root}/README.md", front)
        for p in chosen:
            if p.endswith(".md"):
                text = (WORKSPACE / p).read_bytes().decode("utf-8")
                z.writestr(f"{root}/{p}", unlink_outside(p, text, inside, dangling).encode("utf-8"))
            elif PROJECT.match(p):
                z.writestr(f"{root}/{p}", with_partner_catalog((WORKSPACE / p).read_bytes(), catalog))
            else:
                z.write(WORKSPACE / p, f"{root}/{p}")

    by_top = {}
    for p in chosen:
        by_top[p.split("/")[0]] = by_top.get(p.split("/")[0], 0) + 1
    print(f"{target.relative_to(WORKSPACE).as_posix()}: {len(chosen) + 1} files, {target.stat().st_size // 1024} KB, revision {commit}")
    for top, n in sorted(by_top.items()):
        print(f"  {top}: {n}")
    print(f"{len(dangling)} links to files outside the kit were written as plain text")
    for p, href in dangling:
        print(f"  {p}: {href}")


if __name__ == "__main__":
    main()
