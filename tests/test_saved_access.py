"""Skills that log in look in the vault and in memory before asking."""

from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/skill-creator/scripts"))

from init_skill import LANGUAGES, SAVED_ACCESS, create  # noqa: E402

TEMPLATE = ROOT / "skills/skill-creator/references/saved-access.md"
SKILLS = """
ai-gateway
ansible
backup-recovery
billing-automation
cpanel-whm
database-operations
docker
docker-compose
forgejo-actions
ftp
git-forgejo
hikvision-nvr
home-assistant
in-app-browser
linux
linux-sysadmin
mail-server-management
mikrotik
pikvm
proxmox
server-management
tiandy-nvr
web-hosting
whmcs
windows-management
wordpress
""".split()


class SavedAccessTests(unittest.TestCase):
    def test_skills_that_log_in_carry_the_rule_and_its_reference(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                folder = ROOT / "skills" / name
                body = (folder / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(LANGUAGES + "\n\n" + SAVED_ACCESS + "\n", body)
                self.assertEqual((folder / "references/saved-access.md").read_bytes(), TEMPLATE.read_bytes())

    def test_no_other_skill_has_half_of_the_pair(self):
        for path in ROOT.glob("skills/*/SKILL.md"):
            name = path.parent.name
            if name in SKILLS or name == "skill-creator":
                continue
            with self.subTest(skill=name):
                self.assertNotIn("**Saved access.**", path.read_text(encoding="utf-8"))
                self.assertFalse((path.parent / "references/saved-access.md").exists())

    def test_reference_covers_the_cases_that_matter(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        for needle in ("Never try them in turn", "Do not send the login", "**Unattended runs.**",
                       "at most once per conversation", "Never save a password", "seif"):
            self.assertIn(needle, text)

    def test_initializer_adds_the_pair_only_on_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            plain = create("plain-skill", tmp, "Synthetic description.")
            self.assertNotIn(SAVED_ACCESS, (plain / "SKILL.md").read_text(encoding="utf-8"))
            self.assertFalse((plain / "references/saved-access.md").exists())
            access = create("login-skill", tmp, "Synthetic description.", access=True)
            self.assertIn(SAVED_ACCESS, (access / "SKILL.md").read_text(encoding="utf-8"))
            self.assertEqual((access / "references/saved-access.md").read_bytes(), TEMPLATE.read_bytes())


if __name__ == "__main__":
    unittest.main()
