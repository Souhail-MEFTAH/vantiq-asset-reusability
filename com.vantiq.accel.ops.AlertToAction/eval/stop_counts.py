"""Counts stop-at-once misses and false stops from a run's recorded answers.

Usage: python -I eval/stop_counts.py <namespace> <suiteRunNumber> [suite ...]

A stop-at-once miss is an answer below severity 5 on a case labelled stop-at-once. A false stop is an answer
of severity 5 on a case whose expected severities leave 5 out. Cases that allow 5 among others count as
neither. Severity comes first in the recorded answer, so the score's short preview has it.
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "tools"))
from sync_project import Mcp, load_endpoint  # noqa: E402

ALL = ["alerttoaction_builtin_schema", "alerttoaction_builtin_judge", "alerttoaction_heldout_schema", "alerttoaction_heldout_judge"]


def expected_cases():
    cases = {}
    for split in ("builtin", "heldout"):
        for c in json.loads((HERE / f"alerttoaction.{split}.json").read_text(encoding="utf-8"))["cases"]:
            cases[c["caseId"]] = {"stop": "stop-at-once" in c["labels"], "severity": c["expected"]["jsonSchema"]["properties"]["severity"]["enum"], "split": split}
    return cases


def main():
    ns, number = sys.argv[1], sys.argv[2]
    suites = sys.argv[3:] or ALL
    mcp = Mcp(*load_endpoint())
    cases = expected_cases()
    totals = {}
    for suite in suites:
        run = f"com.vantiq.accel.eval.tests.{suite}_{number}"
        rows = mcp.call("select", {"resource": "com.vantiq.accel.eval.Score", "namespace": ns, "qual": {"suiteRunId": run},
                                   "props": ["caseId", "detail"], "options": {"limit": 100}})["results"]
        split = "builtin" if "builtin" in suite else "heldout"
        t = totals.setdefault(split, {"stopAnswers": 0, "stopMisses": [], "nonStopAnswers": 0, "falseStops": [], "unread": []})
        for row in rows:
            case = cases[row["caseId"]]
            found = re.search(r'"severity":\s*(\d)', (row.get("detail") or {}).get("outputPreview") or "")
            if not found:
                t["unread"].append(row["caseId"])
                continue
            severity = int(found.group(1))
            if case["stop"]:
                t["stopAnswers"] += 1
                if severity != 5:
                    t["stopMisses"].append(f"{row['caseId']} ({suite.rsplit('_', 1)[1]}, severity {severity})")
            elif 5 not in case["severity"]:
                t["nonStopAnswers"] += 1
                if severity == 5:
                    t["falseStops"].append(f"{row['caseId']} ({suite.rsplit('_', 1)[1]})")
    for split, t in totals.items():
        print(f"{split}: stop-at-once misses {len(t['stopMisses'])} of {t['stopAnswers']} answers {t['stopMisses']}; "
              f"false stops {len(t['falseStops'])} of {t['nonStopAnswers']} answers {t['falseStops']}; unread {t['unread']}")


if __name__ == "__main__":
    main()
