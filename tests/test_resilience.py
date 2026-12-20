"""Cross-check offline planning tools with independent small exhaustive examples."""

import itertools
import json
from pathlib import Path
import random
import runpy
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills"


def tool(skill, name):
    folder = ROOT / skill
    return (runpy.run_path(str(folder / "scripts" / f"check_{name}.py")),
            json.loads((folder / "examples" / f"{name}.json").read_bytes()))


class ResilienceTests(unittest.TestCase):
    def test_examples(self):
        for skill, name, args, expected in [
            ("proxmox", "drain", ["--suggest"], 0),
            ("backup-recovery", "restore", [], 1),
            ("server-management", "maintenance", [], 1),
        ]:
            folder = ROOT / skill
            result = subprocess.run([sys.executable, "-I", "-B", f"scripts/check_{name}.py",
                                     f"examples/{name}.json", *args], cwd=folder, capture_output=True)
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertEqual(bool(json.loads(result.stdout)["blockers"]), bool(expected))

    def test_suggest_against_exhaustive_assignments(self):
        module, plan = tool("proxmox", "drain")
        rng = random.Random(681)
        hosts = ["node-b", "node-c"]
        for _ in range(100):
            for m in plan["moves"]:
                m["need_mib"] = rng.randint(1, 12) * 1024
                m["eligible"] = rng.choice([hosts, hosts[:1], hosts[1:]])
            feasible = any(all(sum(m["need_mib"] for m, dest in zip(plan["moves"], assignment)
                                   if dest == host) <= cap
                               for host, cap in zip(hosts, [12288, 8192]))
                           for assignment in itertools.product(*(m["eligible"] for m in plan["moves"])))
            report = module["suggest"](plan)
            self.assertEqual(report["result"] == "ARITHMETIC_ONLY", feasible)
            if feasible:
                self.assertEqual(module["check"](dict(plan, moves=report["proposed_moves"]))["blockers"], [])

    def test_backtrack_and_stop(self):
        module, plan = tool("proxmox", "drain")
        plan["inventory"] = [101, 102, 103, 104, 105]
        plan["moves"] = [{"id": i} for i in plan["inventory"]]
        for guest, need in zip(plan["moves"], [6, 5, 4, 4, 1]):
            guest.update(need_mib=need * 1024, eligible=["node-b", "node-c"], target="node-b")
        self.assertEqual(module["suggest"](plan)["result"], "ARITHMETIC_ONLY")
        self.assertEqual(module["suggest"](plan, limit=1)["result"], "UNKNOWN")
        for guest in plan["moves"]:
            guest["eligible"] = ["node-b"]
        self.assertEqual(module["suggest"](plan)["result"], "BLOCKED")

    def test_common_windows_and_timing(self):
        module, plan = tool("backup-recovery", "restore")
        report = module["evaluate"](plan)
        self.assertEqual(report["newest_common_age_min"], 18)
        self.assertEqual(report["critical_path"], ["provision", "database", "verify"])
        self.assertEqual((report["earliest_finish_min"], report["serial_finish_min"]), (65, 88))
        self.assertEqual(len(report["blockers"]), 2)
        plan.update(rpo_min=18, rto_min=65)
        self.assertFalse(module["evaluate"](plan)["blockers"])
        plan["windows"]["queue"] = [[10, 11]]
        self.assertIsNone(module["evaluate"](plan)["newest_common_age_min"])
        plan["tasks"]["database"]["after"] = ["verify"]
        with self.assertRaises(ValueError):
            module["evaluate"](plan)

    def test_capacity_independent_of_quorum(self):
        module, plan = tool("server-management", "maintenance")
        report = module["evaluate"](plan)
        self.assertNotIn("maintenance", report["blockers"])
        self.assertEqual(report["scenarios"]["node/a"], {"vote_margin": 0, "capacity_margin": -10})
        self.assertEqual(report["scenarios"]["zone/east"]["vote_margin"], -1)
        plan.update(offline=["a"])
        self.assertIn("maintenance", module["evaluate"](plan)["blockers"])
        plan.update(offline=["e"])
        with self.assertRaises(ValueError):
            module["evaluate"](plan)
