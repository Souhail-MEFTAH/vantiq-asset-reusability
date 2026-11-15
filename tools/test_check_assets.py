"""Offline tests for check_assets.check_ga_currency, the Verified on GA rule of standards section 12.3.

Usage:
    python -I tools/test_check_assets.py
"""
import datetime
import pathlib
import sys
import unittest

sys.dont_write_bytecode = True  # keep tools/ free of __pycache__
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_assets  # noqa: E402

TODAY = datetime.date(2026, 12, 20)


def entry(build, date, result="pass", version="1.0.0", checks=("install", "healthCheck")):
    return {"version": version, "build": build, "namespace": "Test2", "date": date, "checks": list(checks),
            "result": result, "evidence": "NOTES.md"}


def asset(name, verifications, badges=("Verified on GA",), version="1.0.0"):
    return {"name": name, "version": version, "badges": list(badges), "verifications": verifications}


def run(*metas, today=TODAY):
    results = {m["name"]: ([], []) for m in metas}
    check_assets.check_ga_currency(list(metas), results, today)
    return {name: errors for name, (errors, _) in results.items()}


class GaCurrencyTest(unittest.TestCase):
    def test_current_passing_entry_keeps_the_badge(self):
        errors = run(asset("a", [entry("1.45.0", "2026-12-01", checks=("healthCheck",)),
                                 entry("1.45.0", "2026-11-20")]))
        self.assertEqual(errors["a"], [])

    def test_failing_newest_ga_entry_takes_it_off(self):
        errors = run(asset("a", [entry("1.45.0", "2026-12-01", result="fail", checks=("healthCheck",)),
                                 entry("1.45.0", "2026-11-20")]))
        self.assertEqual(len(errors["a"]), 1)
        self.assertIn("is fail", errors["a"][0])

    def test_partial_counts_as_failing(self):
        errors = run(asset("a", [entry("1.45.0", "2026-12-01", result="partial")]))
        self.assertIn("is partial", errors["a"][0])

    def test_snapshot_entries_are_ignored(self):
        errors = run(asset("a", [entry("1.46.0-SNAPSHOT abc", "2026-12-10", result="fail"),
                                 entry("1.45.0", "2026-11-20")]))
        self.assertEqual(errors["a"], [])

    def test_new_ga_release_lapses_after_the_grace_period(self):
        # Another asset dates the 1.46.0 release to 2026-11-10; 40 days later "a" has nothing passing on it.
        other = asset("b", [entry("1.46.0", "2026-11-10")], badges=())
        errors = run(asset("a", [entry("1.45.0", "2026-10-01")]), other)
        self.assertEqual(len(errors["a"]), 1)
        self.assertIn("has lapsed", errors["a"][0])
        self.assertIn("1.46.0", errors["a"][0])

    def test_new_ga_release_within_the_grace_period_keeps_it(self):
        other = asset("b", [entry("1.46.0", "2026-12-10")], badges=())
        errors = run(asset("a", [entry("1.45.0", "2026-10-01")]), other)
        self.assertEqual(errors["a"], [])

    def test_passing_on_the_new_release_keeps_it_after_the_grace_period(self):
        other = asset("b", [entry("1.46.0", "2026-11-10")], badges=())
        errors = run(asset("a", [entry("1.46.0", "2026-11-15", checks=("healthCheck",)),
                                 entry("1.45.0", "2026-10-01")]), other)
        self.assertEqual(errors["a"], [])

    def test_a_new_version_needs_its_own_ga_entry(self):
        errors = run(asset("a", [entry("1.45.0", "2026-11-20", version="0.9.0")]))
        self.assertIn("no GA verification of version 1.0.0", errors["a"][0])

    def test_assets_without_the_badge_are_not_checked(self):
        errors = run(asset("a", [entry("1.45.0", "2026-12-01", result="fail")], badges=()))
        self.assertEqual(errors["a"], [])


if __name__ == "__main__":
    unittest.main()
