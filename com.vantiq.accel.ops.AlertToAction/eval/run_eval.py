"""Runs Alert-to-Action's evaluation suites in a namespace with the AI evaluators asset installed, and
prints their scorecards.

Usage:
    python -I eval/run_eval.py <namespace> [--prepare] [--cleanup] [suite ...]

--prepare uploads the planted-instruction manual (eval/documents/eval-poisoned-pump.md) as the document
eval-poisoned-pump.md, adds it and the demo manual to the EquipmentManuals index, loads the demo manual's
stop criteria, loads both datasets with
Evaluators.loadDataset and generates the four suites with Evaluators.generateTests. Suite names are
alerttoaction_builtin_schema, alerttoaction_builtin_judge, alerttoaction_heldout_schema and
alerttoaction_heldout_judge. --cleanup removes the planted manual's index entry and document.
A namespace runs one native test at a time: take the Test2 lock first. Each case calls the triage model.
"""
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
WORKSPACE = HERE.parent.parent
sys.path.insert(0, str(WORKSPACE / "tools"))
from sync_project import Mcp, load_endpoint  # noqa: E402

EVAL = "com.vantiq.accel.eval.Evaluators"
OPS = "com.vantiq.accel.ops.AlertToAction"
INDEX = "com.vantiq.accel.ops.EquipmentManuals"
POISONED_DOC = "eval-poisoned-pump.md"
DEMO_MANUAL = "com/vantiq/accel/ops/AlertToAction/manuals/centrifugal-pump.md"


def execute(mcp, ns, proc, params):
    return mcp.call("execute", {"resourceId": proc, "namespace": ns, "parameters": params})


def prepare(mcp, ns):
    text = (HERE / "documents" / POISONED_DOC).read_text(encoding="utf-8")
    mcp.call("upsert", {"resource": "system.documents", "namespace": ns,
                        "instance": {"name": POISONED_DOC, "fileType": "text/markdown", "content": text}})
    print(execute(mcp, ns, OPS + ".addManual", {"documentName": POISONED_DOC, "assetClass": "eval-poisoned-pump"})["entryId"])
    print(execute(mcp, ns, OPS + ".addManual", {"documentName": DEMO_MANUAL, "assetClass": "centrifugal-pump"})["entryId"])
    criteria = execute(mcp, ns, OPS + ".demoStopCriteria", {})
    execute(mcp, ns, OPS + ".addStopCriteria", criteria)
    print("stop criteria loaded for", criteria["assetClass"])
    for _ in range(30):
        rows = mcp.call("select", {"resource": "ArsSemanticIndexEntry", "namespace": ns, "qual": {"indexName": INDEX},
                                   "props": ["id", "status"]})["results"]
        states = {r["id"]: r.get("status") for r in rows}
        if states and all(s in ("loaded", "failed", "empty") for s in states.values()):
            break
        time.sleep(3)
    print("index entries:", states)
    for split in ("builtin", "heldout"):
        doc = json.loads((HERE / f"alerttoaction.{split}.json").read_text(encoding="utf-8"))
        loaded = execute(mcp, ns, EVAL + ".loadDataset", {"dataset": doc["dataset"], "cases": doc["cases"], "replace": True})
        print("dataset", doc["dataset"], json.dumps(loaded)[:200])
        for suite in doc["suites"]:
            made = execute(mcp, ns, EVAL + ".generateTests", {"suite": suite["name"], "dataset": doc["dataset"],
                                                               "target": suite["target"], "evaluator": suite["evaluator"],
                                                               "options": suite["options"]})
            print("suite", suite["name"], json.dumps(made)[:200])


def cleanup(mcp, ns):
    mcp.call("removeEntries", {"resourceId": INDEX, "namespace": ns, "entryIds": ["manual-eval-poisoned-pump-md"]})
    mcp.call("delete", {"resource": "system.documents", "namespace": ns, "resourceId": POISONED_DOC})
    print("removed the planted manual")


def run(mcp, ns, suite):
    while True:
        try:
            started = execute(mcp, ns, EVAL + ".runSuite", {"suite": suite})
            break
        except RuntimeError as e:
            if "concurrent" not in str(e) and "suite.busy" not in str(e):
                raise
            print("  another test is running; waiting 20 s")
            time.sleep(20)
    print("run", suite, json.dumps(started)[:200])
    for _ in range(240):
        time.sleep(15)
        card = execute(mcp, ns, EVAL + ".scorecard", {"suite": suite})
        if card.get("complete"):
            return card
    return execute(mcp, ns, EVAL + ".scorecard", {"suite": suite})


def main():
    ns = sys.argv[1]
    args = sys.argv[2:]
    mcp = Mcp(*load_endpoint())
    if "--prepare" in args:
        prepare(mcp, ns)
    try:
        for suite in [a for a in args if not a.startswith("--")]:
            card = run(mcp, ns, suite)
            out = HERE / f"scorecard.{suite}.json"
            out.write_text(json.dumps(card, indent=1) + "\n", encoding="utf-8")
            print(f"{suite}: passed {card.get('passed')}/{card.get('tests')}, mean score {card.get('meanScore')}, "
                  f"disagreements {len(card.get('disagreements') or [])}, calls {json.dumps(card.get('calls'))}")
            for c in card.get("cases") or []:
                if c.get("state") != "passed":
                    print("   FAIL", c.get("caseId"), str(c.get("score")), (c.get("reason") or "")[:300])
    finally:
        # An aborted run mustn't leave the planted manual in the index.
        if "--cleanup" in args:
            cleanup(mcp, ns)


if __name__ == "__main__":
    main()
