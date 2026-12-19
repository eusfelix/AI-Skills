"""Offline contracts for performance and log evidence."""
import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1] / "skills"
PERF = ROOT / "performance-engineering"
LOGS = ROOT / "log-analysis"
compare = runpy.run_path(str(PERF / "scripts/compare.py"))["analyze"]
timeline = runpy.run_path(str(LOGS / "scripts/timeline.py"))["analyze"]
CSV = (PERF / "examples/windows.csv").read_text(encoding="utf-8")
EVENTS = (LOGS / "examples/events.jsonl").read_text(encoding="utf-8")


class EvidenceTests(unittest.TestCase):
    def test_survivor_bias(self):
        report = compare(CSV)
        before, after = report["before"], report["after"]
        self.assertEqual((before["success_ms"]["p50"], after["success_ms"]["p50"]), (80, 30))
        self.assertEqual((before["successes_per_s"], after["successes_per_s"]), (0.4, 0.2))
        self.assertEqual(after["within_budget_pct_all_attempts"], 50)
        self.assertEqual(after["failure_pct"], 50)

    def test_nearest_rank_and_empty_success_population(self):
        data = [CSV.splitlines()[0], "before,10,100,error,2"]
        data.extend(f"after,10,100,ok,{i}" for i in range(100, 0, -1))
        report = compare("\n".join(data))
        self.assertIsNone(report["before"]["success_ms"]["p99"])
        self.assertEqual(report["after"]["success_ms"], {"p50": 50, "p95": 95, "p99": 99})

    def test_invalid_samples(self):
        for old, new in [("elapsed_ms", "elapsed_s"), ("10,", "0,"), ("70", "nan"),
                         ("70", "-1"), ("ok", "other"), ("100,", "200,"), ("70", "inf")]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                compare(CSV.replace(old, new, 1))

    def test_sort_ties_and_missing_fields(self):
        report = timeline(EVENTS)
        rows = report["timeline"]
        self.assertEqual([r["line"] for r in rows], [2, 1, 3, 4])
        self.assertEqual(report["invalid_lines"], [5])
        self.assertEqual(rows[1]["trace"], rows[2]["trace"])
        self.assertIsNone(rows[3]["trace"])
        self.assertEqual(report["event_counts"][rows[3]["event"]], 2)

    def test_invalid_and_private_records(self):
        extra = json.loads(EVENTS.splitlines()[0])
        extra.update(source="private-host", trace="private-id", event="private-event", message="private-text")
        report = timeline(EVENTS + json.dumps(extra) + '\n{"time":1,"time":2}\ntruncated')
        self.assertNotIn("private", json.dumps(report))
        self.assertEqual(report["invalid_lines"], [5, 7, 8])
        with self.assertRaises(ValueError):
            timeline(EVENTS.splitlines()[4])
