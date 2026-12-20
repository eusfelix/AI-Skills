"""Offline checks with fabricated release evidence and file listings."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills"


def load(skill, script, fixture):
    folder = ROOT / skill
    return (runpy.run_path(str(folder / "scripts" / script))["evaluate"],
            json.loads((folder / "examples" / fixture).read_bytes()))


class PatchTests(unittest.TestCase):
    def setUp(self):
        self.check, self.plan = load("wordpress", "check_patch.py", "patch.json")
        self.cart = self.plan["items"][0]

    def test_patch_must_reach_running_instance(self):
        self.assertEqual(self.check(self.plan)["blockers"], [["example-cart", "LAB-01", "runtime_differs"]])
        self.cart["running"] = self.cart["target"]
        self.assertEqual(self.check(self.plan)["items"][0]["result"], "retest_required")
        self.cart["retested"] = True
        self.assertFalse(self.check(self.plan)["blockers"])
        self.cart.update(target="2.9.9", running="2.9.9")
        self.assertEqual(self.check(self.plan)["items"][0]["result"], "target_unproven")

    def test_missing_or_uncomparable_versions(self):
        for change in ({"fixed": None}, {"target": "2.11-rc1"}, {"same_line": False},
                       {"running": None}, {"running": "vendor-8.0"}, {"target": "2.010"}):
            plan = dict(self.plan, items=[dict(self.cart, retested=True, **change)])
            self.assertTrue(self.check(plan)["blockers"])

    def test_one_instance_cannot_have_two_targets(self):
        for row in (dict(self.cart), dict(self.cart, advisory="LAB-03", target="9.0")):
            with self.assertRaises(ValueError):
                self.check(dict(self.plan, items=[self.cart, row]))

    def test_other_blockers_remain_visible(self):
        self.plan["items"] = self.plan["items"][1:]
        self.plan.update(incident=True, staging_passed=False, restore_tested=False)
        self.assertEqual(len(self.check(self.plan)["blockers"]), 3)
        self.plan["incident"] = 0
        with self.assertRaises(ValueError):
            self.check(self.plan)


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.check, self.plan = load("ftp", "plan_transfer.py", "transfer.json")

    def test_upload_and_download_are_asymmetric(self):
        report = self.check(self.plan)
        self.assertEqual(report["new_bytes"], 50)
        self.assertEqual(report["keep_destination"], ["uploads/photo.jpg"])
        self.assertEqual(report["skip_verified"], ["assets/logo.svg"])
        self.assertEqual([x["reason"] for x in report["blockers"]], ["content_conflict", "digest_missing"])
        reverse = self.check(dict(self.plan, direction="download"))
        self.assertEqual(reverse["new_bytes"], 500)
        self.assertEqual(reverse["keep_destination"], report["stage_new"])

    def test_unknown_hash_never_proves_equality(self):
        self.plan["local"][3]["sha256"] = None
        self.plan["remote"][0]["bytes"] = 140
        report = self.check(self.plan)
        self.assertEqual([x["reason"] for x in report["blockers"]],
                         ["size_conflict", "content_conflict", "digest_missing"])

    def test_bad_paths(self):
        for name in ("../x", "/tmp/file", "CON.txt", "NUL", "conin$", "CON .txt",
                     "docs/../other", "x:y", "ends.", "a//b", "tmp\\f", "a\nb",
                     "assets", "ASSETS/new.txt", "index.html"):
            self.plan["local"][2]["path"] = name
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.check(self.plan)

    def test_unicode_alias_and_incomplete_inventories(self):
        self.plan["local"][2]["path"] = "caf\u00e9/one"
        self.plan["remote"][3]["path"] = "cafe\u0301/two"
        with self.assertRaises(ValueError):
            self.check(self.plan)
        self.plan["remote"] = []
        self.assertEqual(len(self.check(self.plan)["stage_new"]), 4)
        with self.assertRaises(ValueError):
            self.check(dict(self.plan, complete=False))

    def test_command_lines_and_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fișier test.json"
            path.write_text('{"same":1,"same":2}', encoding="utf-8")
            for skill, script, fixture in (("ftp", "plan_transfer.py", "transfer.json"),
                                            ("wordpress", "check_patch.py", "patch.json")):
                args = [sys.executable, "-I", "-B", str(ROOT / skill / "scripts" / script)]
                def run(item):
                    return subprocess.run([*args, str(item)], cwd=tmp, capture_output=True)
                self.assertEqual(run(path).returncode, 2)
                result = run(ROOT / skill / "examples" / fixture)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertTrue(json.loads(result.stdout)["blockers"])
                plan = json.loads((ROOT / skill / "examples" / fixture).read_bytes())
                if skill == "ftp":
                    plan["remote"] = []
                else:
                    plan["items"] = plan["items"][1:]
                clean = Path(tmp) / "clean.json"
                clean.write_text(json.dumps(plan), encoding="utf-8")
                self.assertEqual(run(clean).returncode, 0)
