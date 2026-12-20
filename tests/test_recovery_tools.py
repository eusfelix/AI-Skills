"""Offline contracts for the two evidence checks."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
BATCH = SKILLS / "error-recovery"
PAGES = SKILLS / "tool-use-discipline"


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.batch = json.loads((BATCH / "examples/batch.json").read_bytes())
        self.pages = json.loads((PAGES / "examples/pages.json").read_bytes())

    def invoke(self, skill, data, code):
        script = "reconcile.py" if skill == BATCH else "check_pages.py"
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "date de probă.json"
            raw = data if isinstance(data, str) else json.dumps(data)
            path.write_text(raw, encoding="utf-8-sig")
            result = subprocess.run(
                [sys.executable, "-B", str(skill / "scripts" / script), str(path)],
                cwd=work, capture_output=True, timeout=10, encoding="utf-8",
            )
            self.assertEqual(path.read_text(encoding="utf-8-sig"), raw)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("private-label", result.stdout + result.stderr)
        if code == 2:
            self.assertFalse(result.stdout)
            return
        report = json.loads(result.stdout)
        self.assertEqual(report["incomplete"], code == 1)
        return report

    def test_journal(self):
        self.assertEqual(self.invoke(BATCH, self.batch, 1)["rows"], {
            "verified": [1], "observe": [2], "reconcile": [3, 6],
            "repair_review": [4], "no_effect_review": [5],
        })
        self.invoke(BATCH, self.batch[:1], 0)
        self.invoke(BATCH, self.batch * 2, 2)

    def test_every_combination_once(self):
        pairs = list(itertools.product(("expected", "none", "wrong", "unknown"), ("no", "yes", "unknown")))
        data = [{"id": f"private-label-{n}", "effect": a, "pending": b} for n, (a, b) in enumerate(pairs)]
        groups = self.invoke(BATCH, data, 1)["rows"]
        self.assertEqual(groups["verified"], [1])
        self.assertEqual(groups["observe"], [5, 11])
        self.assertEqual(groups["repair_review"], [7])
        self.assertEqual(groups["no_effect_review"], [4])
        self.assertEqual(groups["reconcile"], [2, 3, 6, 8, 9, 10, 12])

    def test_duplicate_rows_mask_missing_results(self):
        report = self.invoke(PAGES, self.pages, 1)
        self.assertEqual(report["unique_ids"], 3)
        self.assertEqual({issue for _, issue in report["problems"]},
                         {"total_mismatch", "cursor_loop", "unfinished", "duplicate_id"})
        self.pages["pages"][1].update(ids=["c", "private-label"], next=None)
        self.invoke(PAGES, self.pages, 0)
        self.pages["pages"][1].update(snapshot="changed", cursor="bad")
        self.assertEqual(self.invoke(PAGES, self.pages, 1)["problems"],
                         [[2, "snapshot_changed"], [2, "broken_chain"]])

    def test_empty_page_with_continuation(self):
        self.pages["pages"][0]["ids"] = []
        self.pages["pages"][1].update(ids=["a", "b", "c", "d"], next=None)
        self.invoke(PAGES, self.pages, 0)
        self.pages["pages"][0]["next"] = None
        self.assertIn([2, "broken_chain"], self.invoke(PAGES, self.pages, 1)["problems"])

    def test_malformed_and_oversized(self):
        for skill in (BATCH, PAGES):
            for bad in ([], "{}", " " * 262145, '{"private-label":1,"private-label":2}', "["):
                self.invoke(skill, bad, 2)
        self.batch[1]["pending"] = False
        self.invoke(BATCH, self.batch, 2)
        self.pages["total"] = True
        self.invoke(PAGES, self.pages, 2)
