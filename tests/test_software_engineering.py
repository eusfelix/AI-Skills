"""Offline checks for the packaged reservation review exercise."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


EXAMPLES = Path(__file__).resolve().parents[1] / "skills/software-engineering/examples"


class ReservationReviewTests(unittest.TestCase):
    def replay(self, version, status):
        with tempfile.TemporaryDirectory(prefix="test rezervări ") as work:
            result = subprocess.run(
                [sys.executable, "-B", str(EXAMPLES / "replay.py"), version],
                cwd=work, capture_output=True, encoding="utf-8", timeout=10,
            )
        self.assertEqual(result.returncode, status, result.stderr)
        return json.loads(result.stdout)

    def test_candidate_fails_for_the_expected_reasons(self):
        report = self.replay("candidate", 1)
        self.assertEqual(report["cases"], 13)
        self.assertEqual(set(report["failures"]), {
            "zero", "null", "false", "changed_payload", "same_key_overlap", "last_unit",
        })
        self.assertEqual(report["failures"]["last_unit"]["actual"][1], -1)
        self.assertEqual(report["failures"]["changed_payload"]["actual"][0][1], [200, 1])

    def test_reference_passes_all_replays(self):
        self.assertEqual(self.replay("corrected", 0), {"cases": 13, "failures": {}})

    def test_preserve_first_submission_contract(self):
        baseline = runpy.run_path(str(EXAMPLES / "baseline.py"))["reserve"]
        corrected = runpy.run_path(str(EXAMPLES / "corrected.py"))["reserve"]
        for qty in (None, False, True, 0, 0.0, "", [], {}, -1, 1, 2, 3, 0.5, "1"):
            with self.subTest(quantity=qty):
                old = {"stock": 2, "receipts": []}
                new = {"stock": 2, "receipts": []}
                self.assertEqual(baseline(old, "A", {"quantity": qty}), corrected(new, "A", {"quantity": qty}))
                self.assertEqual(old, new)

    def test_reverse_finish_and_replay_after_lost_response(self):
        api = runpy.run_path(str(EXAMPLES / "corrected.py"))
        state = {"stock": 2, "receipts": []}
        first = api["prepare"](state, "A", {"quantity": 2})
        second = api["prepare"](state, "B", {})
        self.assertEqual(state, {"stock": 2, "receipts": []})
        second()  # response lost
        self.assertEqual(first(), (409, None))
        self.assertEqual(api["reserve"](state, "B", {"quantity": 1}), (200, 1))
        self.assertEqual(api["reserve"](state, "B", {"quantity": 0}), (400, None))
        self.assertEqual(api["reserve"](state, "A", {}), (201, 2))
        self.assertEqual(state, {"stock": 0, "receipts": [("B", 1), ("A", 1)]})

    def test_overlapping_conflicting_payloads(self):
        prepare = runpy.run_path(str(EXAMPLES / "corrected.py"))["prepare"]
        state = {"stock": 4, "receipts": []}
        a = prepare(state, "A", {})
        b = prepare(state, "A", {"quantity": 2})
        self.assertEqual(b(), (201, 1))
        self.assertEqual(a(), (409, None))
        self.assertEqual(state, {"stock": 2, "receipts": [("A", 2)]})
