"""Check every asset's asset.json against the metadata schema and the standards' lifecycle rules.

Each asset folder (`com.vantiq.accel.<domain>.<Name>/`, or `com.<partner>.accel.<domain>.<Name>/` for a
partner's asset) carries an `asset.json` that follows
`standards/asset.schema.json` (standards section 11). This script validates those files without any
third-party package, cross-checks them against the project file and the README, and applies the
lifecycle rules of standards section 12 (labels per stage, badges backed by verifications, Verified on GA kept
current by re-verification, owners from Preview on). With --catalog it also compares the catalog entries in AssetReusability_Catalog through the
Vantiq MCP endpoint. With --index it prints a Markdown table of the assets for a README or landing page.

Usage:
    python tools/check_assets.py [--catalog] [--index] [folder ...]

With no folder it checks every asset folder in this repository. Give one or more asset folders, anywhere on
disk, to check only those: that is how a fork or a partner's own asset is checked.

Exit code 1 when any error is found. Warnings don't fail the run. The token is read from .mcp.json and is
never printed.
"""
import argparse
import datetime
import json
import pathlib
import re
import sys

sys.dont_write_bytecode = True  # keep tools/ free of __pycache__
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_agents_md  # noqa: E402  (a sibling script, not an installed package)
import sync_project  # noqa: E402

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
SCHEMA = json.loads((WORKSPACE / "standards" / "asset.schema.json").read_text(encoding="utf-8"))
VIA_URIS = set(check_agents_md.VIA_LIST.read_text(encoding="utf-8").split())
SHARED_DOCS = "\n".join((WORKSPACE / p).read_text(encoding="utf-8") for p in check_agents_md.SHARED_DOCS)
# The catalog of the current target: tools/targets.json, chosen with ACCEL_TARGET (test unless set).
CATALOG = sync_project.target()["catalog"]
FIXTURES = {"com.vantiq.accel.mcptest.McpServerTest"}  # test fixtures, not accelerators
# Assets whose datasets the AI evaluators asset ships itself (its first evaluator set).
EVAL_HOSTED = {"com.vantiq.accel.guardrails.Guardrails"}
STAGES = SCHEMA["properties"]["stage"]["enum"]
LABELS_BY_STAGE = {
    "Preview": {"Community / Field"},
    "Released": {"Vantiq Validated", "Partner Supported", "Vantiq Supported"},
    "Retired": {"Deprecated"},
}
GA_GRACE_DAYS = 30  # how long a new GA release may go without a passing entry before Verified on GA lapses


def validate(value, schema, path, errors):
    """Validates the subset of JSON Schema that asset.schema.json uses."""
    if "$ref" in schema:
        schema = SCHEMA["$defs"][schema["$ref"].split("/")[-1]]
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: must be {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']}")
    types = schema.get("type")
    if types is not None:
        types = types if isinstance(types, list) else [types]
        names = {"string": str, "boolean": bool, "object": dict, "array": list, "null": type(None)}
        if not any(isinstance(value, names[t]) and not (t != "boolean" and isinstance(value, bool)) for t in types):
            errors.append(f"{path}: expected {'/'.join(types)}, got {type(value).__name__}")
            return
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: {value!r} doesn't match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 10 ** 9):
            errors.append(f"{path}: length {len(value)} is outside the allowed range")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: needs at least {schema['minItems']} item(s)")
        if schema.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
            errors.append(f"{path}: items must be unique")
        for i, item in enumerate(value):
            validate(item, schema.get("items", {}), f"{path}[{i}]", errors)
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing {key}")
        props = schema.get("properties", {})
        for key, item in value.items():
            if key in props:
                validate(item, props[key], f"{path}.{key}", errors)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unknown field {key}")


def is_ga(build):
    """A GA build is any build that isn't a SNAPSHOT."""
    return "SNAPSHOT" not in build


def check_ga_currency(metas, results, today):
    """Takes Verified on GA away when it isn't current (standards section 12.3).

    The badge stays while the newest GA entry for the asset's current version passes. A GA release is dated by
    the first verification any asset records on that build, and the badge lapses when the newest GA release goes
    GA_GRACE_DAYS without a passing entry for the current version on it.
    """
    released = {}
    for meta in metas:
        for v in meta["verifications"]:
            if is_ga(v["build"]):
                released[v["build"]] = min(released.get(v["build"], v["date"]), v["date"])
    latest = max(released, key=lambda build: (released[build], build)) if released else None
    for meta in metas:
        if "Verified on GA" not in meta["badges"]:
            continue
        errors = results[meta["name"]][0]
        ga = [v for v in meta["verifications"] if v["version"] == meta["version"] and is_ga(v["build"])]
        if not ga:
            errors.append(f"badge 'Verified on GA' has no GA verification of version {meta['version']}")
            continue
        newest = max(ga, key=lambda v: v["date"])  # the first of equal dates, since entries are newest first
        if newest["result"] != "pass":
            errors.append(f"badge 'Verified on GA' is off: the newest GA verification "
                          f"({newest['date']}, {newest['build']}) is {newest['result']}")
        due = datetime.date.fromisoformat(released[latest]) + datetime.timedelta(days=GA_GRACE_DAYS)
        if today > due and not any(v["build"] == latest and v["result"] == "pass" for v in ga):
            errors.append(f"badge 'Verified on GA' has lapsed: no passing verification of {meta['version']} "
                          f"on {latest}, first verified {released[latest]}, by {due}")


def check_rules(folder, meta, errors, warnings):
    """Cross-checks against the project and README, and applies the lifecycle rules (standards section 12)."""
    name, version, stage = meta["name"], meta["version"], meta["stage"]
    if folder.name != name:
        errors.append(f"name {name} doesn't match the folder {folder.name}")
    project = folder / "projects" / (name + ".json")
    if project.exists():
        pj = json.loads(project.read_text(encoding="utf-8"))
        accel = (pj.get("ars_properties") or {}).get("accelVersion")
        if accel != version:
            errors.append(f"version {version} but the project's ars_properties.accelVersion is {accel}")
        desc = ((pj.get("options") or {}).get("description") or "").rstrip()
        if not desc.endswith(f"Version {version}."):
            errors.append(f"the project description doesn't end with 'Version {version}.'")
    else:
        errors.append(f"no project file at projects/{name}.json")
    for key in ("readme", "notes"):
        if not (folder / meta[key]).exists():
            errors.append(f"{key} {meta[key]} doesn't exist")

    label = meta["supportLabel"]
    allowed = LABELS_BY_STAGE.get(stage, {"Not listed"})
    if label not in allowed:
        errors.append(f"stage {stage} allows the label {' or '.join(sorted(allowed))}, not {label}")
    if label == "Partner Supported" and not meta.get("partner"):
        errors.append("a Partner Supported asset needs partner.organization and partner.supportContact")
    if stage == "Retired":
        if not meta.get("replacedBy") and not meta.get("retiredOn"):
            errors.append("a retired asset needs replacedBy or retiredOn")
        return

    at_or_after = lambda s: STAGES.index(stage) >= STAGES.index(s)
    if at_or_after("Preview"):
        if not meta["owner"] or not meta["backup"]:
            errors.append(f"stage {stage} needs a named owner and backup")
    elif at_or_after("Planning") and (not meta["owner"] or not meta["backup"]):
        warnings.append("no owner or backup yet: the asset council must name them before Preview")
    if meta["owner"] and meta["owner"] == meta["backup"]:
        errors.append("owner and backup must be different people")

    checks = lambda pred: [v for v in meta["verifications"] if v["result"] == "pass" and pred(v)]
    badge_evidence = {
        "Verified on GA": lambda v: is_ga(v["build"]) and {"install", "healthCheck"} <= set(v["checks"]),
        "AI evaluated": lambda v: "AI evaluation" in v["checks"],
        "Security reviewed": lambda v: "security review" in v["checks"],
    }
    for badge in meta["badges"]:
        if not checks(badge_evidence[badge]):
            errors.append(f"badge {badge!r} has no passing verification behind it")
    if at_or_after("Preview"):
        if "Verified on GA" not in meta["badges"]:
            errors.append(f"stage {stage} needs the 'Verified on GA' badge")
        if meta["callsModels"] and not meta.get("evaluationExempt") and "AI evaluated" not in meta["badges"]:
            errors.append(f"stage {stage} on an asset that calls models needs the 'AI evaluated' badge")
    if at_or_after("Development") and not meta["verifications"]:
        warnings.append("no verifications recorded")
    if "assistantContext" in meta:
        if (folder / meta["assistantContext"]).exists():
            errors += [f"AGENTS.md: {e}" for e in check_agents_md.check_asset(folder, VIA_URIS, SHARED_DOCS)[0]]
        else:
            errors.append(f"assistantContext {meta['assistantContext']} doesn't exist")
    elif at_or_after("Development"):
        warnings.append("no assistantContext yet (standards section 3, item 7)")
    dates = [v["date"] for v in meta["verifications"]]
    if dates != sorted(dates, reverse=True):
        errors.append("verifications must be newest first")
    if meta["verifications"] and meta["verifications"][0]["version"] != version:
        warnings.append(f"the newest verification is for {meta['verifications'][0]['version']}, not {version}")
    # A missing file is already an error above; read what is there so the remaining checks still run.
    readme, notes = ((folder / meta[key]).read_text(encoding="utf-8") if (folder / meta[key]).exists() else ""
                     for key in ("readme", "notes"))
    if at_or_after("Validation"):
        # Gate evidence (standards sections 12.4, 14 and 15). Warnings until the asset tries to leave Validation.
        if meta["agentic"] and "## Responsible AI" not in readme:
            warnings.append("agentic asset: the README has no 'Responsible AI' section yet (standards section 12.4)")
        if "## Privileges and data" not in readme:
            warnings.append("the README has no 'Privileges and data' section yet (standards section 14, item 7)")
        if "## Security review" not in notes:
            warnings.append("no 'Security review' evidence in the notes yet (standards section 14)")
        if meta["callsModels"] and not meta.get("evaluationExempt"):
            if not checks(badge_evidence["AI evaluated"]):
                warnings.append("calls models but has no passing 'AI evaluation' verification (standards section 15)")
            if not list((folder / "eval").glob("*.json")) and meta["name"] not in EVAL_HOSTED:
                warnings.append("calls models but has no eval/*.json dataset (standards section 15)")


def check_catalog(metas, errors_by_asset, whole_catalog=True):
    sys.path.insert(0, str(WORKSPACE / "tools"))
    from sync_project import Mcp, load_endpoint

    mcp = Mcp(*load_endpoint())
    rows = mcp.call("select", {"resource": "ArsCatalogEntry", "namespace": CATALOG, "qual": {"type": "assembly"},
                               "props": ["name", "description"]})
    entries = {r.get("content", r)["name"]: r.get("content", r) for r in rows.get("results", [])}
    for meta in metas:
        errs = errors_by_asset.setdefault(meta["name"], ([], []))[0]
        entry = entries.get(meta["name"])
        if meta["stage"] == "Retired":
            if entry:
                errs.append("retired, but still published in the catalog")
            continue
        if not entry:
            errs.append(f"not published in {CATALOG}")
        elif not (entry.get("description") or "").rstrip().endswith(f"Version {meta['version']}."):
            errs.append(f"the catalog description doesn't end with 'Version {meta['version']}.' (republish)")
    if not whole_catalog:  # only some folders were checked, so the others' entries say nothing
        return
    known = {m["name"] for m in metas} | FIXTURES
    for name in sorted(set(entries) - known):
        errors_by_asset.setdefault(name, ([], []))[1].append("published in the catalog but has no asset.json")


def index_table(metas):
    lines = ["| Asset | Assembly | Version | Class | Stage | Label | Owner | Last verified |",
             "|---|---|---|---|---|---|---|---|"]
    for m in sorted(metas, key=lambda m: (m["stage"] == "Retired", m["title"])):
        last = m["verifications"][0] if m["verifications"] else None
        verified = f"{last['date']} on {last['build']}" if last else "—"
        lines.append(f"| {m['title']} | `{m['name']}` | {m['version']} | {m['class']} | {m['stage']} | "
                     f"{m['supportLabel']} | {m['owner'] or 'unassigned'} | {verified} |")
    return "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--catalog", action="store_true", help="also compare the catalog entries")
    parser.add_argument("--index", action="store_true", help="print a Markdown index of the assets")
    parser.add_argument("folders", nargs="*", type=pathlib.Path,
                        help="asset folders to check; default: every asset folder in this repository")
    args = parser.parse_args()

    metas, results = [], {}
    folders = [f.resolve() for f in args.folders] or sorted(WORKSPACE.glob("com.vantiq.accel.*"))
    for folder in folders:
        if not folder.is_dir():
            if args.folders:
                sys.exit(f"not a folder: {folder}")
            continue
        if folder.name in FIXTURES:
            continue
        errors, warnings = [], []
        results[folder.name] = (errors, warnings)
        path = folder / "asset.json"
        if not path.exists():
            errors.append("no asset.json")
            continue
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"asset.json isn't valid JSON: {e}")
            continue
        validate(meta, SCHEMA, "asset", errors)
        if not errors:
            check_rules(folder, meta, errors, warnings)
            metas.append(meta)
    check_ga_currency(metas, results, datetime.date.today())
    if args.catalog:
        check_catalog(metas, results, whole_catalog=not args.folders)

    failed = False
    for name, (errors, warnings) in sorted(results.items()):
        status = "FAIL" if errors else ("warn" if warnings else "ok")
        failed |= bool(errors)
        print(f"{status:4}  {name}")
        for e in errors:
            print(f"        error: {e}")
        for w in warnings:
            print(f"        warning: {w}")
    if args.index:
        print()
        print(index_table(metas))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
