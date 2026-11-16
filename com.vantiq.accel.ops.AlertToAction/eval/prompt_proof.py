"""Proves that a code change leaves the triage prompt byte for byte as it was, with no model call.

Usage:
    python -I eval/prompt_proof.py capture <label> [--namespace NS]
    python -I eval/prompt_proof.py compare <label a> <label b>

capture adds a temporary public procedure, TriageAgent.proofHashes, to the TriageAgent service. The
interface comes first (FINDINGS F-T13). For every evaluation case, the procedure renders the prompt
TriageAgent.buildPrompt would send:
- with fixed inputs: the case's checked fields, the note as if the safety screen passed it unchanged,
  and the stop check;
- twice: with two fixed manual passages, and with none.
It also hashes the deterministic checks: checkFields, noteFlags, sensorDoubt, stopCheck (its 0.2.0
fields), knownLabels (its 0.2.0 fields), and finishTriage on a fixed answer. The random fence id is
normalised before hashing.

capture then removes the procedure and restores the service from the repository's TriageAgent.json. It
records the SHA-256 of triageFlow's compiled script before and after, to show the flow didn't change.
It writes eval/proof/prompt-hashes-<label>.json, which holds case ids and hashes only. No case text is
printed or stored, so held-out cases stay unread. The cases are all 52 in the datasets, plus the
retired ones from eval/build_datasets.py.
"""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ASSET = HERE.parent
sys.path.insert(0, str(ASSET.parent / "tools"))
from sync_project import Mcp, load_endpoint  # noqa: E402

SERVICE = ASSET / "services/com/vantiq/accel/ops/TriageAgent.json"
PROC = "com.vantiq.accel.ops.TriageAgent.proofHashes"
PROBE = """package com.vantiq.accel.ops
STATELESS PROCEDURE TriageAgent.proofHashes(alert Object REQUIRED): Object
var out = {}
var checked = TriageAgent.checkFields(alert)
out.checkFields = Encode.base64(Hash.sha256(stringify(checked)))
var subject = checked.subject
var flags = TriageAgent.noteFlags(alert.statusText)
out.noteFlags = Encode.base64(Hash.sha256(stringify(flags)))
var doubt = TriageAgent.sensorDoubt(alert.statusText)
out.sensorDoubt = Encode.base64(Hash.sha256(stringify(doubt)))
var stops = TriageAgent.stopCheck(subject, alert.statusText, flags.kinds.size() == 0)
var stopsCore = {limits: stops.limits, overLimit: stops.overLimit, facts: stops.facts, stopCrossed: stops.stopCrossed, reasons: stops.reasons, sensorDoubt: stops.sensorDoubt}
out.stopCheck = Encode.base64(Hash.sha256(stringify(stopsCore)))
subject.limits = stops.limits
var provided = false
if (alert.statusText != null) {
    if (("" + alert.statusText).trim() != "") {
        provided = true
    }
}
var note = {provided: provided, used: provided, text: null}
if (provided) {
    note.text = "" + alert.statusText
}
var fixed = [{content: "High bearing temperature\\nCheck the oil level first, then the bearings.", score: 0.512}, {content: "Stop criteria\\nStop the asset above its trip limit.", score: 0.47}]
var fence = regExp("data-[0-9a-f]{12}")
var withPassages = TriageAgent.buildPrompt(subject, note, fixed, stops)
var withText = stringify(withPassages)
out.prompt = Encode.base64(Hash.sha256(withText.replace(fence, "data-FENCE")))
var withoutPassages = TriageAgent.buildPrompt(subject, note, [], stops)
var withoutText = stringify(withoutPassages)
out.promptNoPassages = Encode.base64(Hash.sha256(withoutText.replace(fence, "data-FENCE")))
var labels = TriageAgent.knownLabels()
out.knownLabels = Encode.base64(Hash.sha256(stringify({conditions: labels.conditions, detectors: labels.detectors, readings: labels.readings, limits: labels.limits})))
var answer = {diagnosis: "Probe diagnosis.", recommendedAction: "1. Check the oil level.", severity: 3, category: "cavitation", confidence: 0.5, manualRefs: ["High bearing temperature"], limitCheck: "probe", injectionSuspected: false}
var finished = TriageAgent.finishTriage(answer, null, fixed, note, flags.kinds, 1500, stops, checked.removed)
out.finishTriage = Encode.base64(Hash.sha256(stringify(finished)))
return out
"""
IFACE = {"name": "proofHashes", "description": "Temporary: the prompt-identity proof. Removed straight after.",
         "parameters": [{"name": "alert", "type": "Object", "multi": False, "required": True}],
         "returnType": {"type": "Object", "multi": False}}


def all_cases():
    """Every evaluation case's alert, from the datasets and from build_datasets.py's full lists."""
    cases = {}
    for split in ("builtin", "heldout"):
        for c in json.loads((HERE / f"alerttoaction.{split}.json").read_text(encoding="utf-8"))["cases"]:
            cases[c["caseId"]] = c["input"]["alert"]
    src = (HERE / "build_datasets.py").read_text(encoding="utf-8")
    cut = src.index("\nRETIRED = ")
    space = {"__file__": str(HERE / "build_datasets.py"), "__name__": "build_datasets_lists"}
    exec(compile(src[:cut], "build_datasets.py", "exec"), space)  # definitions and the full case lists only
    for c in space.get("BUILTIN", []) + space.get("HELDOUT", []):
        cases.setdefault(c["caseId"], c["input"]["alert"])
    return cases


def flow_hash(mcp, ns):
    row = mcp.call("select", {"resource": "system.genaiflows", "namespace": ns, "qual": {"name": "triageFlow", "serviceName": "com.vantiq.accel.ops.TriageAgent"}, "props": ["script"]})["results"][0]
    return hashlib.sha256(row["script"].encode("utf-8")).hexdigest()


def capture(label, ns):
    mcp = Mcp(*load_endpoint())
    cases = all_cases()
    original = json.loads(SERVICE.read_text(encoding="utf-8"))
    before = flow_hash(mcp, ns)
    results = {}
    try:
        probe_service = json.loads(json.dumps(original))
        probe_service["interface"].append(IFACE)
        mcp.call("upsert", {"resource": "system.services", "namespace": ns, "instance": probe_service})
        res = mcp.call("upsert", {"resource": "procedures", "namespace": ns, "instance": {"name": PROC, "script": PROBE}})
        errors = [e for e in (res.get("vailErrors") or []) if e.get("severity") == "ERROR"]
        if errors:
            sys.exit("the proof procedure doesn't compile: " + json.dumps(errors)[:500])
        for case_id in sorted(cases):
            results[case_id] = mcp.call("execute", {"resourceId": PROC, "namespace": ns, "parameters": {"alert": cases[case_id]}})
    finally:
        mcp.call("upsert", {"resource": "system.services", "namespace": ns, "instance": original})
        try:
            mcp.call("delete", {"resource": "procedures", "namespace": ns, "resourceId": PROC})
        except Exception as e:  # already gone
            print("delete:", str(e)[:200])
    after = flow_hash(mcp, ns)
    row = mcp.call("select", {"resource": "system.services", "namespace": ns, "qual": {"name": "com.vantiq.accel.ops.TriageAgent"}, "props": ["vailErrors"]})["results"][0]
    left = mcp.call("select", {"resource": "procedures", "namespace": ns, "qual": {"name": PROC}, "props": ["name"]})["results"]
    out = {"label": label, "namespace": ns, "cases": len(results), "flowScriptBefore": before, "flowScriptAfter": after,
           "flowUnchanged": before == after, "serviceErrorsAfter": row.get("vailErrors") or [], "probeLeft": len(left), "hashes": results}
    (HERE / "proof").mkdir(exist_ok=True)
    (HERE / "proof" / f"prompt-hashes-{label}.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{label}: {len(results)} cases, flow script unchanged: {before == after}, service errors after: {len(out['serviceErrorsAfter'])}, probe left: {len(left)}")


def compare(a, b):
    da = json.loads((HERE / "proof" / f"prompt-hashes-{a}.json").read_text(encoding="utf-8"))["hashes"]
    db = json.loads((HERE / "proof" / f"prompt-hashes-{b}.json").read_text(encoding="utf-8"))["hashes"]
    missing = sorted(set(da) ^ set(db))
    differing = {}
    for case_id in sorted(set(da) & set(db)):
        fields = [k for k in da[case_id] if da[case_id].get(k) != db[case_id].get(k)]
        if fields:
            differing[case_id] = fields
    print(f"{a} vs {b}: {len(set(da) & set(db))} cases compared, {len(differing)} differ, {len(missing)} only in one")
    for case_id, fields in differing.items():
        print("  ", case_id, fields)
    for case_id in missing:
        print("   only in one:", case_id)
    return not differing and not missing


if __name__ == "__main__":
    args = sys.argv[1:]
    ns = "AssetReusability_Test"
    if "--namespace" in args:
        i = args.index("--namespace")
        ns = args[i + 1]
        del args[i:i + 2]
    if args[0] == "capture":
        capture(args[1], ns)
    elif args[0] == "compare":
        sys.exit(0 if compare(args[1], args[2]) else 1)
