"""Check inert scope comparison and CLI exit codes."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/command-validation"
EXAMPLE = json.loads((SKILL / "examples/drift.json").read_bytes())


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.plan = copy.deepcopy(EXAMPLE["expected"])
        self.pair = {"expected": EXAMPLE["expected"], "observed": self.plan}

    def run_check(self, value, code):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "comandă test.json"
            raw = value if isinstance(value, str) else json.dumps(value)
            path.write_text(raw, encoding="utf-8-sig")
            result = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(SKILL / "scripts/compare_scope.py"), str(path)],
                cwd=work, capture_output=True, encoding="utf-8", timeout=10,
            )
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertNotIn("private-value", result.stdout + result.stderr)
            self.assertFalse((Path(work) / "marker").exists())
            if code != 2:
                return json.loads(result.stdout)

    def test_example(self):
        self.assertEqual(self.run_check(EXAMPLE, 1), {
            "changed_fields": ["context"], "changed_argument_positions": [2, 3],
            "added_targets": 1, "removed_targets": 0,
        })

    def test_target_identity(self):
        self.run_check(self.pair, 0)
        self.plan.update(targets=["node-b"], shell="bash", identity="other", host="remote")
        report = self.run_check(self.pair, 1)
        self.assertEqual(report["changed_fields"], ["host", "shell", "identity"])
        self.assertEqual((report["added_targets"], report["removed_targets"]), (1, 1))

    def test_arguments_stay_inert(self):
        self.plan["argv"] += ["", "$(touch marker)", "private-value", "New-Item marker"]
        self.assertEqual(self.run_check(self.pair, 1)["changed_argument_positions"], [3, 4, 5, 6])

    def test_invalid_inputs(self):
        for targets in ([], ["a", "a"], [None], ["  "]):
            self.plan["targets"] = targets
            self.run_check(self.pair, 2)
        self.run_check('{"private-value":1,"private-value":2}', 2)
        self.run_check(" " * 262145, 2)
