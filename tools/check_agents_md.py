"""Check each asset's AGENTS.md against the files on disk (standards section 9, item 9).

An asset's AGENTS.md (standards section 3, item 7) is read by AI coding assistants, so every name in it has to
be real. This script reads the asset's project, service, type and flow files and checks the AGENTS.md at the
root of the asset folder:

- every signature written as `name(p: T, q?: T): R` must equal the service interface: the procedure name, the
  parameter names and order, the optional marks, the types and the return type;
- every `vantiq://via/...` URI must be one the Vantiq MCP server lists (tools/via_uris.txt, refreshed by hand
  from the server's resources/list);
- every public procedure, setting and event of the asset must be mentioned;
- once the asset ships the file as a document, the document copy must have the same text as the root copy.

Every other backticked name should exist in the asset folder, in docs/FINDINGS-1.45.md or in
standards/ASSET_STANDARDS.md. Names found nowhere are reported as warnings to check by hand, since a
placeholder such as `<code>` is legitimate.

Usage:
    python -I tools/check_agents_md.py [<assembly> ...]

With no assembly, every asset folder that has an AGENTS.md is checked. Exit code 1 when any error is found.
"""
import argparse
import json
import pathlib
import re
import sys
from collections import Counter

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
VIA_LIST = WORKSPACE / "tools" / "via_uris.txt"
SHARED_DOCS = ("docs/FINDINGS-1.45.md", "standards/ASSET_STANDARDS.md")
TEXT_SUFFIXES = {".json", ".vail", ".md", ".py", ".txt", ".js"}
# Resource folders whose file paths name a resource (package dots become folders in the export form).
NAMED_KINDS = ("rules", "sources", "topics", "semanticindexes", "collaborationtypes", "eventgenerators", "llms")

TOKEN = re.compile(r"`([^`\n]+)`")
SIGNATURE = re.compile(r"^(?:[\w.]+\.)?(\w+)\((.*)\)(?::\s*(\S+))?$")
PARAMETER = re.compile(r"^(\w+)(\?)?\s*:\s*(.+)$")
WORD = re.compile(r"[A-Za-z_]\w*")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def type_name(spec, untyped):
    """Renders an interface type the way AGENTS.md writes it, with `[]` for a multi value."""
    return (spec.get("type") or untyped) + ("[]" if spec.get("multi") else "")


def read_interface(folder):
    """Returns the asset's public procedures, events, settings and every name defined on disk."""
    project = load_json(folder / "projects" / f"{folder.name}.json")
    settings = list(project.get("configurationProperties") or {})
    names = set(settings)
    for ref in project.get("visibleResources", []) + project.get("resources", []):
        names.add(ref["resourceReference"].split("/", 2)[-1])

    procedures, events = {}, []
    for path in sorted((folder / "services").rglob("*.json")):
        service = load_json(path)
        qualified = service["name"]
        short = qualified.rsplit(".", 1)[-1]
        names.add(qualified)
        for event in service.get("eventTypes") or {}:
            names.add(event)
            events.append(event)
        for proc in service.get("interface", []):
            names.update((proc["name"], f"{short}.{proc['name']}"))
            procedures.setdefault(proc["name"], []).append({
                "service": qualified,
                "params": [[p["name"], type_name(p, "Any"), bool(p.get("required"))]
                           for p in proc.get("parameters", [])],
                "returns": type_name(proc.get("returnType") or {}, ""),
            })
        package = folder / "procedures" / pathlib.Path(*qualified.split(".")[:-1])
        names.update(p.stem[len(short) + 1:] for p in package.glob(f"{short}_*.vail"))

    for path in sorted((folder / "genaiflows").rglob("*.json")):
        names.add(load_json(path).get("name"))
    for path in sorted((folder / "types").rglob("*.json")):
        type_def = load_json(path)
        names.add(type_def["name"])
        names.update(type_def.get("properties") or {})
    for kind in NAMED_KINDS:
        base = folder / kind
        for path in sorted(base.rglob("*.*")):
            if path.name.endswith("._vqmeta"):
                continue
            name = re.sub(r"\.(json|vail)$", "", ".".join(path.relative_to(base).parts))
            names.update((name, name.rsplit(".", 1)[-1]))
    names.discard(None)
    return procedures, events, settings, names


def check_signature(token, match, procedures, errors):
    """Compares one written signature with every interface procedure of that name."""
    name, args, returns = match.group(1), match.group(2).strip(), match.group(3)
    written = []
    for arg in (a.strip() for a in args.split(",") if a.strip()):
        param = PARAMETER.match(arg)
        written.append([param.group(1), param.group(3).strip(), param.group(2) is None] if param else [arg, None, None])
    if any(written == c["params"] and (returns is None or returns == c["returns"]) for c in procedures[name]):
        return True
    expected = "; ".join(
        "{}({}): {} in {}".format(name, ", ".join(f"{n}{'' if req else '?'}: {t}" for n, t, req in c["params"]),
                                  c["returns"], c["service"])
        for c in procedures[name])
    errors.append(f"signature `{token}` doesn't match the interface: {expected}")
    return False


def check_asset(folder, via_uris, shared):
    """Returns (errors, warnings, counts) for one asset's AGENTS.md."""
    errors, warnings, counts = [], [], Counter()
    doc = (folder / "AGENTS.md").read_text(encoding="utf-8")
    procedures, events, settings, names = read_interface(folder)
    corpus = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in sorted(folder.rglob("*"))
                       if p.is_file() and p.name != "AGENTS.md" and p.suffix in TEXT_SUFFIXES)

    unknown = set()
    for token in (m.group(1).strip() for m in TOKEN.finditer(doc)):
        signature = SIGNATURE.match(token)
        if signature and signature.group(1) in procedures and (":" in signature.group(2) or signature.group(3)):
            counts["signatures"] += check_signature(token, signature, procedures, errors)
        elif signature and ":" in signature.group(2):
            errors.append(f"no public procedure {signature.group(1)} for `{token}`")
        elif token.startswith("vantiq://via/"):
            if token in via_uris:
                counts["VIA links"] += 1
            else:
                errors.append(f"`{token}` isn't a VIA resource the server lists")
        elif token.startswith("{"):
            missing = [w for w in WORD.findall(token) if w not in corpus]
            if missing:
                unknown.add(f"fields {', '.join(missing)} in `{token[:60]}`")
            else:
                counts["field lists"] += 1
        else:
            core = re.sub(r"\(.*\)$", "", token)
            if core in names or core.split("/")[-1] in names or core.rsplit(".", 1)[-1] in names:
                counts["names"] += 1
            elif core in corpus or token in corpus:
                counts["found in the asset"] += 1
            elif core in shared or token in shared:
                counts["found in shared docs"] += 1
            else:
                unknown.add(f"`{token}`")
    warnings += [f"{u} is found nowhere: check it by hand" for u in sorted(unknown)]

    for kind, items, mentioned in (
        ("public procedure", procedures, lambda p: re.search(rf"\b{re.escape(p)}\b", doc)),
        ("setting", settings, lambda s: s in doc),
        ("event", events, lambda e: e in doc),
    ):
        errors += [f"{kind} {item} isn't mentioned" for item in items if not mentioned(item)]

    shipped = folder / "documents" / pathlib.Path(*folder.name.split(".")) / "AGENTS.md"
    if not shipped.exists():
        warnings.append("not shipped as a document yet (standards section 3, item 7)")
    elif shipped.read_text(encoding="utf-8").replace("\r\n", "\n") != doc.replace("\r\n", "\n"):
        errors.append(f"the document copy {shipped.relative_to(folder).as_posix()} differs from the root AGENTS.md")
    counts["lines"] = doc.count("\n") + 1
    return errors, warnings, counts


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("assemblies", nargs="*", help="assembly names; default: every asset with an AGENTS.md")
    args = parser.parse_args()

    folders = ([WORKSPACE / name for name in args.assemblies] if args.assemblies
               else sorted(f.parent for f in WORKSPACE.glob("com.vantiq.accel.*/AGENTS.md")))
    via_uris = set(VIA_LIST.read_text(encoding="utf-8").split())
    shared = "\n".join((WORKSPACE / p).read_text(encoding="utf-8") for p in SHARED_DOCS)

    failed = False
    for folder in folders:
        if not (folder / "AGENTS.md").exists():
            errors, warnings, counts = [f"no AGENTS.md in {folder.name}"], [], Counter()
        else:
            errors, warnings, counts = check_asset(folder, via_uris, shared)
        failed |= bool(errors)
        status = "FAIL" if errors else ("warn" if warnings else "ok")
        summary = ", ".join(f"{n} {k}" for k, n in counts.items() if k != "lines")
        print(f"{status:4}  {folder.name}  ({counts['lines']} lines; {summary})")
        for e in errors:
            print(f"        error: {e}")
        for w in warnings:
            print(f"        warning: {w}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
