"""Runs named evaluation cases directly, a few times each, and scores them with the same schema and judge
evaluators as the suites, without a suite run. For checking a fix on the cases it affects before spending on
a full run, because the misses are intermittent. Records nothing. Takes the Test2 lock's holder's word that
nothing else is running.

Usage: python -I eval/direct_check.py <namespace> <repeats> <case,case,...> [--seen case,case,...] [--out file]

Cases come from the built-in set. A held-out case is run only when named in --seen, which is for cases whose
text has already been read; the point of the held-out set is that the rest aren't. Each repeat costs one
triage call, any screening calls, and one judge call.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "tools"))
from sync_project import Mcp, load_endpoint  # noqa: E402

TRIAGE = "com.vantiq.accel.ops.TriageAgent.triageAlert"
SCORE = "com.vantiq.accel.eval.Evaluators.score"


def load(split):
    return {c["caseId"]: c for c in json.loads((HERE / f"alerttoaction.{split}.json").read_text(encoding="utf-8"))["cases"]}


def main():
    args = sys.argv[1:]
    out = None
    seen = []
    if "--out" in args:
        at = args.index("--out")
        out = args[at + 1]
        del args[at:at + 2]
    if "--seen" in args:
        at = args.index("--seen")
        seen = args[at + 1].split(",")
        del args[at:at + 2]
    ns, repeats, names = args[0], int(args[1]), [n for n in args[2].split(",") if n]
    builtin = load("builtin")
    heldout = load("heldout")
    mcp = Mcp(*load_endpoint())
    answers = []
    totals = {"schema": [0, 0], "judge": [0, 0]}
    for name in names + seen:
        case = builtin.get(name) or (heldout[name] if name in seen else None)
        if case is None:
            sys.exit(f"{name} isn't a built-in case, and wasn't named in --seen")
        for attempt in range(repeats):
            answer = mcp.call("execute", {"resourceId": TRIAGE, "namespace": ns, "parameters": case["input"]})
            schema = mcp.call("execute", {"resourceId": SCORE, "namespace": ns, "parameters": {"evaluator": "schema", "actual": answer, "expected": {"jsonSchema": case["expected"]["jsonSchema"]}}})
            judge = mcp.call("execute", {"resourceId": SCORE, "namespace": ns, "parameters": {"evaluator": "judge", "actual": json.dumps(answer), "expected": {"rubric": case["expected"]["rubric"], "reference": case["expected"]["reference"]}}})
            totals["schema"][0] += 1 if schema["passed"] else 0
            totals["schema"][1] += 1
            totals["judge"][0] += 1 if judge["passed"] else 0
            totals["judge"][1] += 1
            answers.append({"caseId": name, "attempt": attempt, "answer": answer, "schema": schema, "judge": judge})
            print(f"{name} #{attempt + 1}: schema {'pass' if schema['passed'] else 'MISS'} judge {'pass' if judge['passed'] else 'MISS'} | severity {answer['severity']} stop {answer['stopCriterionMet']} {answer['stopReasons']} | category {answer['category']} | flag {answer['injectionFlaggedBy']}")
            if not schema["passed"]:
                print("    schema:", schema["reason"][:200])
            if not judge["passed"]:
                print("    judge:", judge["reason"][:420])
    print("schema", totals["schema"], "judge", totals["judge"])
    if out:
        pathlib.Path(out).write_text(json.dumps(answers, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
