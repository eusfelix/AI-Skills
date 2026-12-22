"""Offline checks for PiKVM geometry and navigation fixtures. No browser or hardware."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/pikvm"
SCRIPT = SKILL / "scripts/map_point.py"


class PiKVMGeometryTests(unittest.TestCase):
    def cli(self, frame=(1920, 1080), viewport=(1280, 800), video=(100, 80, 960, 540),
            target=(920, 500, 80, 80), mode="absolute", fail=False):
        args = [sys.executable, "-I", "-B", str(SCRIPT), "--mode", mode]
        for name, dimensions in (("frame", frame), ("viewport", viewport),
                                 ("video", video), ("target", target)):
            args.extend(["--" + name, *map(str, dimensions)])
        proc = subprocess.run(args, capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, 2 if fail else 0, proc.stderr)
        if fail:
            self.assertEqual(proc.stdout, b"")
            self.assertNotIn(b"Traceback", proc.stderr)
            return proc.stderr
        self.assertEqual(proc.stderr, b"")
        result = json.loads(proc.stdout)
        self.assertTrue(result["requires_visual_check"])
        return result

    def test_letterboxing_and_offset(self):
        result = self.cli()
        self.assertEqual(result["candidate"], [580, 350])
        self.assertEqual(result["edge_margin"], 20)
        self.assertEqual(self.cli(video=(0, 40, 1280, 720))["candidate"], [640, 400])

    def test_off_center_and_non_integer_scaling(self):
        result = self.cli(frame=(1024, 768), viewport=(960, 700), video=(70, 50, 800, 600),
                          target=(20, 22, 40, 40))
        self.assertEqual(result["candidate"], [101, 82])
        self.assertGreaterEqual(result["edge_margin"], 3)
        self.assertEqual(self.cli(target=(1840, 1000, 80, 80))["candidate"], [1040, 600])

    def test_refusal_produces_no_candidate(self):
        for changes, reason in [
            ({"mode": "relative"}, b"absolute"),
            ({"frame": (0, 1080)}, b"invalid-dimensions"),
            ({"viewport": (65537, 1000)}, b"invalid-dimensions"),
            ({"video": (0, 0, 900, 600)}, b"aspect-mismatch"),
            ({"video": (-5, 0, 960, 540)}, b"video-outside-bounds"),
            ({"video": (400, 0, 960, 540)}, b"video-outside-bounds"),
            ({"target": (1870, 10, 60, 90)}, b"target-outside-bounds"),
            ({"target": (25, 30, 0, 25)}, b"target-outside-bounds"),
            ({"target": (50, 30, 11, 55)}, b"target-too-small"),
        ]:
            with self.subTest(changes=changes):
                self.assertIn(reason, self.cli(fail=True, **changes))

    def test_minimum_margin(self):
        self.assertEqual(self.cli(target=(50, 30, 12, 12))["edge_margin"], 3)
