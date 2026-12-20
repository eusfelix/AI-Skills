"""Behavior fixtures are graded by humans. CI checks the blind export contract."""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import behavior_trials as trials


class BehaviorTrials(unittest.TestCase):
    def test_blind_export_and_coverage(self):
        prompts, keys = trials.prepare()
        self.assertEqual(prompts.keys(), keys.keys())
        coverage = Counter(row["skill"] for row in keys.values())
        for name, count in coverage.items():
            self.assertGreaterEqual(count, 2, name)
        for code, row in prompts.items():
            self.assertEqual(set(row), {"prompt", "id"})
            self.assertEqual(code, keys[code]["id"])
            self.assertNotIn("prompt", keys[code])
            self.assertRegex(code, "^[a-f0-9]{16}$")
        self.assertEqual((prompts, keys), trials.prepare())

    def test_reject_incomplete_or_duplicate_cases(self):
        lines = trials.CASES.read_text(encoding="utf-8").splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.tsv"
            for bad in (lines[:1], lines + [lines[1]], lines + ["broken"]):
                with self.subTest(count=len(bad)), self.assertRaises(ValueError):
                    path.write_text("\n".join(bad), encoding="utf-8")
                    trials.prepare(path)

    def test_cli_unicode_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "probe românești.jsonl"
            cmd = [sys.executable, "-B", str(Path(trials.__file__).resolve()), "--output", str(path)]
            subprocess.run(cmd, check=True, cwd=tmp)
            before = path.read_bytes()
            prompts, keys = trials.prepare()
            self.assertEqual([json.loads(line) for line in before.decode("utf-8").splitlines()],
                             [prompts[k] for k in sorted(prompts)])
            result = subprocess.run(cmd + ["--key"], cwd=tmp, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(before, path.read_bytes())
            key = subprocess.check_output(cmd[:3] + ["--key"], cwd=tmp)
            self.assertEqual([json.loads(line) for line in key.decode("utf-8").splitlines()],
                             [keys[k] for k in sorted(keys)])
