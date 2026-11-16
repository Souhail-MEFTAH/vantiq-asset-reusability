"""Scores a run's held-out suites on the unread cases and the read cases separately, from saved scorecards.

Usage: python -I eval/split_scores.py <scorecard folder>

The unread cases are those labelled heldout-v2: written from the manual alone by separate sessions and not
read by anyone tuning the triage. The read cases are the rest of the held-out set. Prints, for each
held-out suite, the unread, read and whole-set pass counts, and for every suite the cases that didn't pass.
Reads only the local files; the case text is never printed.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
folder = pathlib.Path(sys.argv[1])
heldout = json.loads((HERE / "alerttoaction.heldout.json").read_text(encoding="utf-8"))["cases"]
unread = {c["caseId"] for c in heldout if "heldout-v2" in c["labels"]}
for suite in ("builtin_schema", "builtin_judge", "heldout_schema", "heldout_judge"):
    card = json.loads((folder / f"scorecard.alerttoaction_{suite}.json").read_text(encoding="utf-8"))
    cases = card["cases"]
    passed = {c["caseId"] for c in cases if c["state"] == "passed"}
    missed = sorted(c["caseId"] for c in cases if c["state"] != "passed")
    line = f"{suite}: {len(passed)} of {len(cases)}"
    if suite.startswith("heldout"):
        ids = {c["caseId"] for c in cases}
        u = ids & unread
        r = ids - unread
        line += f" | unread {len(passed & u)} of {len(u)} | read {len(passed & r)} of {len(r)}"
    print(line)
    if missed:
        print("   not passed:", ", ".join(missed))
