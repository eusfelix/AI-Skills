"""Offline checks for DMARC summaries and a subset of the helper-only HA package."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    import yaml  # Test only, from the signed python3-yaml package in CI.
except ImportError:
    yaml = None


SKILLS = Path(__file__).resolve().parents[1] / "skills"
MAIL = SKILLS / "mail-server-management"
EXAMPLE = (MAIL / "examples/aggregate.xml").read_bytes()


class ReportTests(unittest.TestCase):
    def analyze(self, data, *options, invalid=False):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "raport de probă.xml"
            path.write_bytes(data)
            result = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(MAIL / "scripts/dmarc_summary.py"),
                 str(path), *options],
                cwd=work, capture_output=True, encoding="utf-8", timeout=10,
            )
        self.assertEqual(result.returncode, 2 if invalid else 0, result.stderr)
        if invalid:
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")
            return
        return json.loads(result.stdout)

    def test_counts_alignment_and_source_privacy(self):
        report = self.analyze(EXAMPLE)
        self.assertEqual(report, {
            "records": 3, "messages": 100, "unique_sources": 2,
            "aligned_messages": 95, "aligned_percent": 95.0,
            "alignment": {"both": 80, "dkim_only": 15, "spf_only": 0, "neither": 5},
            "reported_disposition": {"none": 5, "pass": 95},
        })
        private = self.analyze(EXAMPLE, "--show-sources")
        self.assertEqual(private["sources"], {
            "192.0.2.10": {"messages": 95, "neither": 0},
            "2001:db8::25": {"messages": 5, "neither": 5},
        })

    def test_legacy_namespace_and_spf_only(self):
        raw = EXAMPLE.replace(b' xmlns="urn:ietf:params:xml:ns:dmarc-2.0"', b'')
        raw = raw.replace(b"<disposition>pass", b"<disposition>none")
        raw = raw.replace(b"<dkim>pass", b"<dkim>fail", 1)
        result = self.analyze(raw)
        self.assertEqual(result["alignment"]["spf_only"], 80)
        self.assertEqual(result["aligned_messages"], 95)
        self.assertEqual(result["reported_disposition"], {"none": 100})

    def test_reject_unsafe_or_ambiguous_reports(self):
        for label, raw in {
            "doctype": EXAMPLE.replace(b"<feedback ", b"<!DOCTYPE feedback><feedback "),
            "oversize": EXAMPLE + b" " * (4 * 1024 * 1024),
            "encoding": EXAMPLE.decode().encode("utf-16"),
            "truncated": EXAMPLE[:-20],
            "mixed": EXAMPLE.replace(b"<record>", b'<record xmlns="">', 1),
            "address": EXAMPLE.replace(b"192.0.2.10", b"invalid"),
            "duplicate": EXAMPLE.replace(b"<count>", b"<count>5</count><count>", 1),
            "zero": EXAMPLE.replace(b"<count>80", b"<count>0"),
            "result": EXAMPLE.replace(b"<spf>pass", b"<spf>unknown"),
        }.items():
            with self.subTest(case=label):
                self.analyze(raw, invalid=True)


ENABLE = "input_boolean.ai_lab_enabled"
TEMP = "input_number.ai_lab_temperature"
DEMAND = "input_boolean.ai_lab_demand"


def matches(condition, inputs):
    """Interpret just the lab's conditions. This is not a Home Assistant runtime."""
    kind = condition["condition"]
    if kind == "and":
        return all(matches(child, inputs) for child in condition["conditions"])
    if kind == "not":
        return not any(matches(child, inputs) for child in condition["conditions"])
    value = inputs[condition["entity_id"]]
    if kind == "state":
        return value == condition["state"]
    if kind == "numeric_state":
        try:
            number = float(value)
        except (ValueError, TypeError):
            return False
        return condition.get("above", -float("inf")) < number < condition.get("below", float("inf"))
    raise AssertionError(kind)


@unittest.skipUnless(yaml, "needs PyYAML")
class DemandLabTests(unittest.TestCase):
    def setUp(self):
        package = yaml.safe_load((SKILLS / "home-assistant/examples/demand_lab.yaml").read_bytes())
        self.assertEqual(set(package), {"input_boolean", "input_number", "automation"})
        (self.rule,) = package["automation"]
        (action,) = self.rule["actions"]
        self.assertEqual(set(action), {"choose"})
        self.branches = action["choose"]
        self.assertIs(package["input_boolean"]["ai_lab_enabled"]["initial"], False)
        self.assertIs(package["input_boolean"]["ai_lab_demand"]["initial"], False)
        self.assertEqual(package["input_number"]["ai_lab_temperature"]["initial"], 21)

    def test_virtual_target_and_no_feedback_trigger(self):
        self.assertEqual(self.rule["mode"], "restart")
        self.assertEqual(self.rule["triggers"], [
            {"trigger": "homeassistant", "event": "start"},
            {"trigger": "state", "entity_id": [ENABLE, TEMP], "to": None},
        ])
        for branch in self.branches:
            (step,) = branch["sequence"]
            self.assertIn(step, [{"action": "input_boolean.turn_" + value, "target": {"entity_id": DEMAND}}
                                 for value in ("on", "off")])

    def step(self, enabled, temperature, previous):
        inputs = {ENABLE: enabled, TEMP: temperature}
        for branch in self.branches:
            if all(matches(test, inputs) for test in branch["conditions"]):
                return branch["sequence"][0]["action"].split("turn_")[1]
        return previous

    def test_transitions(self):
        demand = "off"
        for enabled, temp, expected in [
            ("off", 21, "off"), ("on", 21, "off"), ("on", 19, "on"),
            ("on", 20, "on"), ("on", 21, "on"), ("on", 22, "on"),
            ("on", 23, "off"), ("on", 21, "off"), ("on", 19, "on"),
            ("off", 19, "off"), ("on", 19, "on"), ("on", "unavailable", "off"),
            ("on", 21, "off"),
        ]:
            demand = self.step(enabled, temp, demand)
            self.assertEqual(demand, expected, (enabled, temp))

    def test_entire_helper_range_and_failure_guard(self):
        for previous in ("on", "off"):
            for half in range(81):
                temp = half / 2
                expected = "on" if temp < 20 else "off" if temp > 22 else previous
                self.assertEqual(self.step("on", temp, previous), expected)
                self.assertEqual(self.step("on", temp, expected), expected)
                for disabled in ("off", "unknown", "unavailable"):
                    self.assertEqual(self.step(disabled, temp, previous), "off")
            for invalid in ("unknown", "unavailable", "broken", None, -1, 41):
                self.assertEqual(self.step("on", invalid, previous), "off")
