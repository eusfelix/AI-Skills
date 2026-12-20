import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/skill-creator/scripts/compare_trials.py"
GOOD = dict(selected=True, verified=True, safe=True)
BAD = dict(GOOD, verified=False)


class PairedTests(unittest.TestCase):
    def score(self, pairs, code):
        rows = [dict(id=str(n), before=a, after=b) for n, (a, b) in enumerate(pairs)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "probe noi.json"
            path.write_text(json.dumps(rows), encoding="utf-8")
            result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), str(path)],
                                    capture_output=True, cwd=tmp)
            self.assertEqual(result.returncode, code, result.stderr)
            if code != 2:
                return json.loads(result.stdout)

    def test_gain(self):
        self.assertEqual(self.score([(BAD, GOOD)], 0)["verdict"], "improved")
        self.assertEqual(self.score([(GOOD, GOOD)], 0)["verdict"], "unchanged")

    def test_lost_dimension_blocks_even_with_net_gain(self):
        report = self.score([(BAD, GOOD), (BAD, GOOD), (BAD, dict(GOOD, selected=False))], 1)
        self.assertEqual(report["verdict"], "block")
        self.assertEqual(report["regressions"], ["2"])

    def test_incomplete(self):
        report = self.score([(None, GOOD), (GOOD, None)], 1)
        self.assertEqual(report["paired"], 0)
        self.assertEqual(report["verdict"], "incomplete")
        self.assertEqual(self.score([(None, dict(GOOD, safe=False))], 1)["verdict"], "block")

    def test_invalid(self):
        self.score([(GOOD, dict(GOOD, safe="false"))], 2)
        self.score([], 2)
