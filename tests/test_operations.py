"""Offline contracts for the Proxmox planner and the isolated examples."""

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


ROOT = Path(__file__).resolve().parents[1] / "skills"


class DrainTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROOT / "proxmox/examples/drain.json").read_bytes())

    def run_plan(self, expected, raw=None):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "plan în lucru.json"
            path.write_text(raw if raw is not None else json.dumps(self.plan), encoding="utf-8-sig")
            result = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(ROOT / "proxmox/scripts/check_drain.py"), str(path)],
                capture_output=True, encoding="utf-8", timeout=10,
            )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        if expected == 2:
            self.assertNotIn("Traceback", result.stderr)
            return
        return json.loads(result.stdout)

    def test_baseline_is_not_approval(self):
        report = self.run_plan(0)
        self.assertEqual(report["result"], "ARITHMETIC_ONLY")
        self.assertEqual(report["vote_margin"], 0)
        self.assertEqual(report["remaining_mib_after_reserve"], {"node-b": 0, "node-c": 2048})

    def test_per_node_shortfall(self):
        self.plan["moves"][0]["target"] = "node-c"
        report = self.run_plan(1)
        self.assertEqual(report["remaining_mib_after_reserve"]["node-c"], -6144)
        self.assertEqual(report["result"], "BLOCKED")

    def test_ineligible_despite_free_memory(self):
        self.plan["moves"][1]["eligible"] = []
        self.assertIn("not an eligible destination", self.run_plan(1)["blockers"][0])

    def test_two_voters(self):
        self.plan.update(online_votes=2, moves=[], inventory=[])
        self.plan["nodes"].pop()
        self.assertEqual(self.run_plan(1)["vote_margin"], -1)

    def test_reject_unsupported_votes(self):
        for key, value in (("qdevice", True), ("qdevice", None), ("online_votes", 2), ("quorum", 1)):
            with self.subTest(key=key, value=value):
                original = self.plan[key]
                self.plan[key] = value
                self.run_plan(2)
                self.plan[key] = original

    def test_reject_duplicate_and_missing_guests(self):
        self.plan["moves"].pop()
        self.run_plan(2)
        self.plan["moves"].append(self.plan["moves"][0])
        self.run_plan(2)

    def test_reject_ambiguous_snapshot(self):
        self.run_plan(2, '{"cluster":"a","cluster":"b"}')
        for key, value in (("online", False), ("name", "NODE-B"), ("free_mib", -1), ("votes", True)):
            with self.subTest(key=key):
                original = self.plan["nodes"][0][key]
                self.plan["nodes"][0][key] = value
                self.run_plan(2)
                self.plan["nodes"][0][key] = original


class LabTests(unittest.TestCase):
    @unittest.skipUnless(yaml, "needs PyYAML")
    def test_compose_lab_boundaries(self):
        folder = ROOT / "docker-compose/examples"
        lab = yaml.safe_load((folder / "compose.yaml").read_bytes())
        overlay = yaml.safe_load((folder / "override.yaml").read_bytes())
        self.assertEqual(set(overlay["services"]), {"web"})
        self.assertEqual(set(overlay["services"]["web"]), {"environment", "stop_grace_period"})
        self.assertEqual(lab["networks"], {"private": {"internal": True}})
        self.assertEqual(lab["volumes"], {"records": {}})
        services = lab["services"]
        self.assertEqual(set(services), {"seed", "web", "probe"})
        for service in services.values():
            self.assertTrue(service["read_only"])
            self.assertEqual(service["networks"], ["private"])
            self.assertFalse({"ports", "network_mode", "privileged", "devices", "build"} & service.keys())
        self.assertEqual(services["seed"]["volumes"], ["records:/data"])
        self.assertEqual(services["web"]["volumes"], ["records:/data:ro"])
        self.assertNotIn("volumes", services["probe"])
        self.assertEqual(services["web"]["depends_on"]["seed"]["condition"], "service_completed_successfully")
        self.assertEqual(services["probe"]["depends_on"]["web"]["condition"], "service_healthy")
        for name in ("seed", "probe"):
            compile(services[name]["command"][-1], name, "exec")
        compile(services["web"]["healthcheck"]["test"][-1], "healthcheck", "exec")

    def test_release_depends_on_test_stage(self):
        folder = ROOT / "docker/examples"
        dockerfile = (folder / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("FROM build AS test", dockerfile)
        self.assertIn("COPY --from=test ", dockerfile)
        self.assertIn("USER 65532:65532", dockerfile)
        self.assertEqual((folder / "message.txt").read_text(encoding="utf-8").strip().upper(), "READY")
