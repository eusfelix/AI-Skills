"""Offline contracts for the global OpenCode instructions and copyable setup."""

import json
from pathlib import Path
import re
import unittest

from scripts import check_selection


ROOT = Path(__file__).resolve().parents[1]
BASE = "https://raw.githubusercontent.com/eusfelix/AI-Skills/main/"
FILES = ("instructions/reasoning.md", "instructions/skill-routing.md")
HELPERS = {
    "project-memory", "secrets-vault", "error-recovery", "tool-use-discipline",
    "software-engineering", "in-app-browser", "command-validation", "structured-reasoning", "decision-making", "task-planning", "skill-orchestrator",
    "anti-hallucination", "self-verification", "root-cause-analysis", "context-management",
}
ROUTE = re.compile(r"\| ([^|`]+) \| `([a-z0-9-]+)` \|")


def parse_routes(text):
    """Read the actual routing table, never substitute catalog descriptions."""
    table = [line for line in text.splitlines() if line.startswith("|")]
    routes = {}
    for line in table[2:]:
        match = ROUTE.fullmatch(line)
        if not match:
            raise ValueError(f"Malformed routing row: {line}")
        trigger, name = match.groups()
        if name in routes or trigger.strip() in routes.values():
            raise ValueError(f"Duplicate route: {line}")
        routes[name] = trigger.strip()
    if routes.keys() != HELPERS:
        raise ValueError(f"Missing or unexpected helpers: {sorted(HELPERS ^ routes.keys())}")
    return routes


class InstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = [(ROOT / path).read_text(encoding="utf-8") for path in FILES]
        cls.routes = parse_routes(cls.docs[1])
        cls.catalog = {r["id"]: r for r in json.loads((ROOT / "catalog.json").read_bytes())["skills"]}
        cls.index = {r["name"]: r for r in json.loads((ROOT / "skills/index.json").read_bytes())["skills"]}

    def test_compact_global_guidance(self):
        self.assertLessEqual(sum(len(doc.split()) for doc in self.docs), 480)
        for doc in self.docs:
            self.assertTrue(doc.startswith("# "))
            self.assertIn("`safe-mode`", doc)
            self.assertNotRegex(doc, r"\b(TODO|TBD|FIXME)\b|\x00|\ufffd")
        self.assertIn("`skill`", self.docs[1])

    def test_references_resolve_in_both_catalogs(self):
        # Inline code is reserved for skill IDs and the OpenCode skill tool.
        ids = set(re.findall(r"`([^`]+)`", "\n".join(self.docs))) - {"skill"}
        self.assertEqual(ids, HELPERS | {"safe-mode"})
        for name in sorted(ids):
            with self.subTest(name=name):
                self.assertIn(name, self.catalog)
                self.assertIn(name, self.index)
                self.assertIn("SKILL.md", self.index[name]["files"])
                self.assertTrue((ROOT / "skills" / name / "SKILL.md").is_file())
                self.assertEqual(self.index[name]["version"], self.catalog[name]["version"])

    def test_lexical_triggers_against_bilingual_cases(self):
        cases = check_selection.read_cases(check_selection.CASES, set(self.catalog))
        subset = [row for row in cases if row[1] == "-" or set(row[1].split("+")) <= HELPERS]
        self.assertTrue(any("+" in expected for _, expected, _ in subset))
        self.assertTrue(any(expected == "-" for _, expected, _ in subset))
        _, errors = check_selection.evaluate(self.routes, subset)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_specific_domain_requests_do_not_need_extra_helpers(self):
        cases = check_selection.read_cases(check_selection.CASES, set(self.catalog))
        domains = {"proxmox", "mail-server-management", "web-design", "linux-sysadmin", "safe-mode"}
        controls = [(lang, "-", prompt) for lang, name, prompt in cases if name in domains]
        self.assertGreaterEqual(len(controls), 2 * len(domains))
        _, errors = check_selection.evaluate(self.routes, controls)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_detect_mistakes_in_routing_table(self):
        src = self.docs[1]
        row = next(line for line in src.splitlines() if ROUTE.fullmatch(line))
        for broken in (src.replace(row, ""), src + "\n" + row, src.replace("`task-planning`", "`missing-id`")):
            with self.assertRaises(ValueError):
                parse_routes(broken)
        swapped = dict(self.routes)
        a, b = "task-planning", "context-management"
        swapped[a], swapped[b] = swapped[b], swapped[a]
        cases = check_selection.read_cases(check_selection.CASES, set(self.catalog))
        _, failures = check_selection.evaluate(swapped, [c for c in cases if c[1] in (a, b)])
        self.assertTrue(failures, "Swapped triggers must fail even with valid IDs")

    def setup_section(self, title, expected):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        section = readme.split(f"### {title}\n", 1)[1].split("\n### ", 1)[0]
        prompt, = re.findall(r"```text\n(.*?)\n```", section, re.S)
        example, = re.findall(r"```json\n(.*?)\n```", section, re.S)
        self.assertEqual(json.loads(example), expected)
        self.assertEqual(re.findall(r"https?://\S+", prompt), next(iter(expected.values())))
        return section, prompt

    def test_standard_setup_only_registers_catalog(self):
        section, prompt = self.setup_section("OpenCode setup on a new machine", {"skills": [BASE + "skills/"]})
        self.assertIn("Leave the instructions array unchanged", prompt)
        self.assertNotIn("instructions/", section)
        self.assertIn(BASE + "skills/index.json", section)

    def test_optional_setup_only_registers_instructions(self):
        section, prompt = self.setup_section("Optional OpenCode reasoning and routing",
                                             {"instructions": [BASE + path for path in FILES]})
        self.assertIn("Leave the skills array unchanged", prompt)
        for path in FILES:
            self.assertIn(f"]({path})", section)
