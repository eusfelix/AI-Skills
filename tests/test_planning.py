"""Offline release planning checks using only synthetic dependencies."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/task-planning"


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((SKILL / "examples/release.json").read_bytes())

    def run_plan(self, data, error=None):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "plan în lucru.json"
            raw = data if isinstance(data, str) else json.dumps(data)
            path.write_text(raw, encoding="utf-8-sig")
            result = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(SKILL / "scripts/check_plan.py"), str(path)],
                cwd=work, capture_output=True, encoding="utf-8", timeout=10,
            )
            self.assertEqual(path.read_text(encoding="utf-8-sig"), raw)
        if error is not None:
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_release_example(self):
        self.assertEqual(self.run_plan(self.plan), {
            "done": ["build"], "blocked": ["test"], "unknown": [],
            "ready": ["notes"], "waiting": {"publish": ["test", "notes"]},
        })

    def test_uncertain_attempt_cannot_unlock_publication(self):
        self.plan[1].update(state="unknown", note="fixture timeout")
        self.plan[2].update(state="done", note="draft saved")
        report = self.run_plan(self.plan)
        self.assertEqual(report["unknown"], ["test"])
        self.assertEqual(report["ready"], [])
        self.assertEqual(report["waiting"], {"publish": ["test"]})
        self.plan[1].update(state="done", note="v7 report verified")
        self.assertEqual(self.run_plan(self.plan[::-1])["ready"], ["publish"])

    def test_cycle_missing_and_premature_completion(self):
        cases = [
            (0, {"needs": ["publish"]}, "dependency cycle"),
            (3, {"needs": ["missing"]}, "missing prerequisites"),
            (3, {"needs": ["test", "test"]}, "distinct IDs"),
            (3, {"state": "done", "note": "incorrect"}, "unfinished prerequisites"),
            (1, {"note": " "}, "provide a text note"),
            (1, {"state": "probably"}, "invalid state"),
            (0, {"id": "test"}, "duplicate task ID"),
            (3, {"command": "ignored"}, "must contain only"),
        ]
        for index, change, error in cases:
            with self.subTest(change=change):
                plan = deepcopy(self.plan)
                plan[index].update(change)
                self.run_plan(plan, error)

    def test_invalid_inputs(self):
        self.run_plan([], "nonempty array")
        self.run_plan('[{"id": "build", "id": "skip"}]', "duplicate JSON field")
        self.run_plan("[", "Expecting value")
