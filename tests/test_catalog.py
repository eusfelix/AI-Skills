"""Offline distribution and helper regression tests. Run after catalog.py build."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


class CatalogTests(unittest.TestCase):
    def test_memory_database_never_packaged(self):
        from scripts.catalog import skill_files
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for filename, payload in [("memory.sqlite3-journal", b"fixture"),
                                      ("note-example.md", b"# Project note\n\n## Revision\n"),
                                      ("innocent.txt", b"SQLite format 3\0test")]:
                path = directory / filename
                path.write_bytes(payload)
                with self.assertRaises(ValueError):
                    skill_files(directory)
                path.unlink()

    def test_documented_examples(self):
        names = {path.parent.name for path in ROOT.glob("skills/*/SKILL.md")}
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        scenarios = (ROOT / "evaluation/scenarios.md").read_text(encoding="utf-8")
        for name in sorted(names):
            with self.subTest(name=name):
                self.assertIn(f"](skills/{name}/SKILL.md)", readme)
                rows = [row for row in scenarios.splitlines() if row.startswith(f"| {name} |")]
                self.assertEqual(len(rows), 1)
                self.assertRegex(rows[0], r"^\| [^|]+ \| [^|]+ \| [^|]+ \| [^|]+ \|$")

    def test_shared_mode_and_portable_paths(self):
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        self.assertIn("safe-mode", {item["id"] for item in catalog["skills"]})
        seen = set()
        for item in catalog["skills"]:
            with self.subTest(skill=item["id"]):
                if item["id"] == "safe-mode":
                    self.assertNotIn("safe-mode", item["dependencies"])
                else:
                    self.assertIn("safe-mode", item["dependencies"])
                    self.assertIn("`safe-mode`", (ROOT / item["path"]).read_text(encoding="utf-8"))
                for filename in item["files"]:
                    self.assertNotIn(filename.casefold(), seen)
                    seen.add(filename.casefold())
                    for part in filename.split("/"):
                        self.assertNotRegex(part, r'[<>:"\\|?*]|[. ]$')
                        self.assertNotRegex(part.upper(), r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)")

    def test_distribution_matches_sources(self):
        index = json.loads((ROOT / "skills/index.json").read_text(encoding="utf-8"))
        clients = ("opencode/.opencode/skills", "claude/.claude/skills", "codex/.agents/skills")
        names = {entry["name"] for entry in index["skills"]}
        self.assertEqual(names, {p.stem for p in (DIST / "archives").glob("*.zip")})
        for client in clients:
            self.assertEqual(names, {p.name for p in (DIST / client).iterdir() if p.is_dir()})
        for entry in index["skills"]:
            name = entry["name"]
            with self.subTest(name=name), ZipFile(DIST / "archives" / f"{name}.zip") as archive:
                paths = [f"{name}/{path}" for path in entry["files"]]
                self.assertCountEqual(archive.namelist(), paths)
                for path in paths:
                    source = (ROOT / "skills" / path).read_bytes()
                    self.assertEqual(archive.read(path), source, path)
                    for client in clients:
                        self.assertEqual((DIST / client / path).read_bytes(), source, path)


class HelperTests(unittest.TestCase):
    def check_cli(self, script, args, expected, code=0):
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "skills" / script), *args],
            text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(proc.returncode, code, proc.stderr)
        for line in expected:
            self.assertIn(line, proc.stdout.splitlines())

    def test_break_even(self):
        cases = [
            (85, 69, 800, 36, ["Result at capacity: -224", "Minimum units to cover costs: 50",
                               "Units above capacity needed: 14"]),
            (120, 70, 600, 10, ["Result at capacity: -100", "Minimum units to cover costs: 12"]),
            ("0.45", "0.15", 1, 5, ["Minimum units to cover costs: 4", "Result at capacity: 0.50"]),
            ("91.22", 69, 800, 36, ["Result at capacity: -0.08"]),
            ("91.23", 69, 800, 36, ["Result at capacity: 0.28"]),
            (2, 2, 10, 100, ["No break-even at nonnegative volume."]),
            (2, 3, 0, 100, ["Break-even at zero volume. No profitable volume."]),
            ("NaN", 3, 0, 100, None),
            (1, 0, 1, -1, None),
        ]
        for price, variable, fixed, capacity, expected in cases:
            with self.subTest(price=price, capacity=capacity):
                args = ["--price", str(price), "--variable", str(variable),
                        "--fixed", str(fixed), "--capacity", str(capacity)]
                self.check_cli("business-analysis/scripts/break_even.py", args,
                               expected or [], 2 if expected is None else 0)

    def test_prefixes(self):
        cases = [
            (["192.0.2.0/25", "192.0.2.64/26"], ["192.0.2.64/26 is inside 192.0.2.0/25",
                                                "Overlapping pairs: 1"]),
            (["192.0.2.0/25", "192.0.2.128/25"], ["Overlapping pairs: 0"]),
            (["2001:db8::/32", "2001:db8::/32", "192.0.2.0/25"],
             ["Duplicate: 2001:db8::/32", "Overlapping pairs: 1"]),
            (["192.0.2.1/25", "192.0.2.64/26"], None),
            (["192.0.2.1", "192.0.2.64/26"], None),
        ]
        for args, expected in cases:
            with self.subTest(prefixes=args):
                self.check_cli("network-engineering/scripts/check_prefixes.py", args,
                               expected or [], 2 if expected is None else 0)
