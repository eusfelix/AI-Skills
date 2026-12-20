"""Exercise the documented ledger fixture through the installed-style CLI."""

import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/billing-automation"


class LedgerTests(unittest.TestCase):
    def setUp(self):
        guide = (SKILL / "references/ledger.md").read_text(encoding="utf-8")
        self.raw = guide.split("```json\n", 1)[1].split("\n```", 1)[0]
        self.data = json.loads(self.raw)

    def cli(self, code=0, raw=None):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "plăți test.json"
            sample.write_text(raw if raw is not None else json.dumps(self.data), encoding="utf-8-sig")
            p = subprocess.run([sys.executable, "-I", "-B", str(SKILL / "scripts/reconcile.py"),
                                str(sample)], cwd=tmp, capture_output=True, timeout=10)
            self.assertEqual(p.returncode, code, p.stderr)
            return json.loads(p.stderr if code == 2 else p.stdout)

    def test_documented_fixture_is_order_independent(self):
        for rows in itertools.permutations(self.data["events"]):
            self.data["events"] = list(rows) + [rows[0]]
            result = self.cli()
            self.assertEqual(result["net"], 8500)
            self.assertEqual(result["additional_events_same_operation"], 1)
            self.assertEqual(result["repeat_deliveries"], 1)

    def test_mismatch_and_multiple_refunds(self):
        self.data["events"].append(dict(self.data["events"][0], event="e4", operation="r2", amount=500))
        result = self.cli(1)
        self.assertEqual(result["net_minus_ledger"], -500)
        self.data["events"][-1]["amount"] = 9000
        self.assertEqual(self.cli(2)["error"], "refund-exceeds-capture")

    def test_ambiguous_data_fails_closed(self):
        self.assertEqual(self.cli(2, '{"account":"x","account":"y"}')["error"], "duplicate-field")
        for update, error in [
            ({"account": "other"}, "mixed-scope"), ({"invoice": "other"}, "mixed-scope"),
            ({"currency": "EUR"}, "mixed-scope"), ({"amount": True}, "invalid-minor-units"),
            ({"amount": 1.5}, "invalid-minor-units"), ({"amount": 15}, "operation-conflict"),
            ({"event": "e2"}, "event-conflict"), ({"kind": "pending"}, "final-captures-and-refunds-only")
        ]:
            with self.subTest(update=update):
                self.data = json.loads(self.raw)
                self.data["events"][0].update(update)
                self.assertEqual(self.cli(2)["error"], error)
        self.data["events"] = [self.data["events"][-1]]
        self.assertEqual(self.cli(2)["error"], "unmatched-refund")
