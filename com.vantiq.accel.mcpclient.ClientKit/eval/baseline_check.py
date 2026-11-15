"""Checks a scorecard against standards section 15 before a baseline. Test material.

    python -I baseline_check.py <scorecard.json> <dataset.json>

Every entry in disagreements must (1) carry the label expected-error in the dataset, (2) have a passing
evaluator score, and (3) have native failures that are only the denied or refused call's Error records.
Prints each disagreement with its native failure reasons and exits 1 if any fails a condition.
"""
import json
import pathlib
import sys

MARKERS = ("has not been authorized to execute", "changed tools since they were approved")

card = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
dataset = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
labelled = {c["caseId"] for c in dataset["cases"] if "expected-error" in c.get("labels", [])}
cases = {c["testName"]: c for c in card.get("cases", [])}
ok = card.get("complete") is True
for name in card.get("disagreements", []):
    c = cases.get(name, {})
    failures = c.get("nativeFailures") or []
    checks = {
        "labelled": c.get("caseId") in labelled,
        "score passed": (c.get("score") or 0) >= (c.get("threshold") or 1.0),
        "only denial or refusal errors": bool(failures) and all(any(m in f for m in MARKERS) for f in failures),
    }
    good = all(checks.values())
    ok = ok and good
    print(("OK  " if good else "BAD ") + str(c.get("caseId")), checks)
    for f in failures:
        print("      ", f[:220])
print("baseline allowed" if ok else "baseline blocked")
sys.exit(0 if ok else 1)
