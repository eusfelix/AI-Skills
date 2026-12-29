"""Skills are written in English and must serve users in any language."""

from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "skills/skill-creator/scripts"))

from init_skill import LANGUAGES, create  # noqa: E402
from scripts.catalog import load_metadata  # noqa: E402


class LanguageTests(unittest.TestCase):
    def test_every_skill_replies_in_the_language_of_the_user(self):
        paths = sorted(ROOT.glob("skills/*/SKILL.md"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(skill=path.parent.name):
                body = path.read_text(encoding="utf-8").split("\n---\n", 1)[1]
                self.assertEqual(body.count(LANGUAGES), 1)
                # It must be read before any procedure.
                self.assertRegex(body[:body.index(LANGUAGES)], r"\A\s*# [^\n]+\n\n\Z")

    def test_descriptions_have_a_romanian_example(self):
        for path in sorted(ROOT.glob("skills/*/SKILL.md")):
            with self.subTest(skill=path.parent.name):
                self.assertRegex(load_metadata(path)["description"], "„[^”]+”")

    def test_new_skills_start_with_the_language_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = create("sample-skill", tmp, "Synthetic description.")
            self.assertIn(LANGUAGES, (root / "SKILL.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
