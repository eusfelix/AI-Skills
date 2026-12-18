"""Check the regression harness itself, including failures that should block CI."""

import json
from pathlib import Path
import tempfile
import unittest

from scripts import check_selection as selection


class SelectionTests(unittest.TestCase):
    def setUp(self):
        rows = json.loads((selection.ROOT / "catalog.json").read_bytes())["skills"]
        self.descriptions = {row["id"]: row["description"] for row in rows}
        self.cases = selection.read_cases(selection.CASES, set(self.descriptions))

    def test_accents_case_hyphens_and_repetition(self):
        self.assertEqual(selection.words("Spațiul LIBER"), selection.words("spatiul liber"))
        self.assertEqual(selection.words("reţea Wi-Fi"), selection.words("rețea wi fi"))
        index = selection.Index({"blue": "pachete pierdute", "red": "lumină aprinsă"})
        self.assertEqual(index.rank("LUMINA aprinsa")[0][0], "red")
        self.assertEqual(index.rank("pachete pachete pachete"), [])

    def test_competing_alternatives_and_ties(self):
        ranking = [("one", 4), ("two", 4), ("three", 2)]
        self.assertFalse(selection.matches("one", ranking))
        self.assertFalse(selection.matches("one|three", ranking))
        self.assertTrue(selection.matches("two|one", ranking))
        self.assertTrue(selection.matches("two+one", ranking))
        self.assertFalse(selection.matches("one+two", ranking[:1]))
        self.assertFalse(selection.matches("one+two", ranking[:2] + [("other", 4)]))
        self.assertTrue(selection.matches("-", []))
        self.assertFalse(selection.matches("-", ranking))

    def test_catalog_and_mutated_descriptions(self):
        self.assertEqual(selection.description_errors(self.descriptions), [])
        _, failures = selection.evaluate(self.descriptions, self.cases)
        self.assertEqual(failures, [])
        # Swapping bodies while leaving names unchanged must break real prompt selection.
        a, b = "mail-server-management", "home-assistant"
        descriptions = dict(self.descriptions)
        descriptions[a], descriptions[b] = descriptions[b], descriptions[a]
        _, failures = selection.evaluate(descriptions, self.cases)
        for skill in (a, b):
            self.assertTrue(any(f"expected {skill}," in failure for failure in failures))

    def test_duplicate_generic_and_oversized_descriptions(self):
        first = next(iter(self.descriptions.values()))
        self.assertTrue(selection.description_errors({"one": first, "two": first.upper()}))
        for bad in ("", "word " * 48, "TODO " + first, first * 2):
            with self.subTest(text=bad[:12]):
                self.assertTrue(selection.description_errors({"one": bad}))

    def test_fixture_integrity(self):
        fixture = selection.CASES.read_text(encoding="utf-8")
        header, first, rest = fixture.split("\n", 2)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "selecție invalidă.tsv"
            for corrupt in (
                header + "\n" + rest,
                fixture + first + "\n",
                fixture + "en\tunknown-id\tAn invented task\n",
                fixture + "fr\t-\tUn exemple\n",
                fixture + "ro\t-\t\n",
                fixture + "en\t-\ttoo\tmany\n",
            ):
                path.write_text(corrupt, encoding="utf-8")
                with self.assertRaises(ValueError):
                    selection.read_cases(path, set(self.descriptions))
