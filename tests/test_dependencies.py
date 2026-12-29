"""Skills must work without installed packages, so a package cannot become a supply chain attack."""

import ast
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = {
    "package.json", "package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb",
    "deno.json", "deno.lock", "requirements.txt", "pyproject.toml", "setup.py", "setup.cfg", "pipfile", "pipfile.lock",
    "poetry.lock", "uv.lock", "composer.json", "composer.lock", "gemfile", "cargo.toml", "go.mod",
}
# OpenCode loads this plugin and provides the module itself. Nothing is downloaded.
HOST_MODULES = {"skills/secrets-vault/scripts/opencode_browser.js": {"effect"}}
# Reads nested example YAML in tests only. CI uses the signed Debian package.
TEST_MODULES = {"yaml"}
JS_IMPORT = re.compile(r"""(?:\brequire\s*\(|\bimport\s*\(|\bfrom|^\s*import)\s*(["'`])([^"'`\n]+)\1""", re.M)
RUNNER = re.compile(
    r"""(?<![\w./@-])(?:npx|bunx|uvx|pipx|corepack
    |(?:npm|pnpm|yarn|bun|deno)(?:\.cmd)?\s+(?:exec|x|dlx|i|install|ci|add|create|init)
    |(?:pip[\d.]*|uv|poetry|conda|gem|cargo|go|composer|cpan|luarocks)\s+(?:install|add|get|require|tool|pip)
    |ensurepip|ansible-galaxy\s+(?:\w+\s+)?install|Install-(?:Module|Script|Package|PSResource)
    |(?:curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b[^\n`]*\|\s*(?:sudo\s+)?(?:ba|z|da)?(?:sh|iex|python\d?|node)\b
    )(?![\w-])""", re.X | re.I)
# In a program the name alone is enough, because arguments can be passed as a list.
STARTED = re.compile(r"""["'](?:[^"'\s]*/)?(?:npx|npm|pnpm|yarn|bunx|uvx|uv|pipx|pip3?|ensurepip)(?:\.cmd|-cli\.js)?["']""", re.I)
PROGRAMS = {".py", ".js", ".mjs", ".cjs", ".ts", ".ps1", ".cmd", ".bat", ".sh"}


def python_imports(source):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            yield node.module.split(".")[0]


def commands(text):
    """Return code blocks and inline code. Plain sentences may name a tool to forbid it."""
    fenced = re.findall(r"^\s*(`{3,}|~{3,})[^\n]*\n(.*?)^\s*\1", text, re.M | re.S)
    rest = re.sub(r"^\s*(`{3,}|~{3,})[^\n]*\n.*?^\s*\1", "", text, flags=re.M | re.S)
    return "\n".join([body for _, body in fenced] + re.findall(r"`([^`\n]+)`", rest))


def problems(name, text, local=frozenset()):
    """Return what makes one repository file depend on a package."""
    path = Path(name)
    found = []
    if path.name.lower() in MANIFESTS or re.fullmatch(r"requirements[\w.-]*\.txt", path.name.lower()):
        found.append("package manifest")
    if path.suffix == ".py":
        allowed = sys.stdlib_module_names | local | (TEST_MODULES if path.parts[0] == "tests" else set())
        found += [f"imports {module}" for module in python_imports(text) if module not in allowed]
    elif path.suffix in {".js", ".mjs", ".cjs", ".ts"}:
        found += [f"imports {module}" for _, module in JS_IMPORT.findall(text)
                  if not module.startswith(("node:", "./", "../")) and module not in HOST_MODULES.get(name, set())]
    if path.parts[0] != "tests":
        code = commands(text) if path.suffix == ".md" else text
        found += [f"runs {match.group().strip()}" for match in RUNNER.finditer(code)]
        if path.suffix in PROGRAMS:
            found += [f"starts {match.group()}" for match in STARTED.finditer(text)]
    return found


class DependencyTests(unittest.TestCase):
    def test_repository_needs_no_packages(self):
        listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                                capture_output=True, check=True).stdout.decode("utf-8").split("\0")
        names = [name for name in listed if name and (ROOT / name).is_file()]
        self.assertGreater(len(names), 100)
        for name in names:
            folder = (ROOT / name).parent
            local = {item.stem for item in folder.glob("*.py")} | {"scripts", "evaluation"}
            if not name.startswith("skills/"):
                local |= {item.stem for item in ROOT.glob("skills/skill-creator/scripts/*.py")}
            with self.subTest(file=name):
                self.assertEqual(problems(name, (ROOT / name).read_text(encoding="utf-8"), frozenset(local)), [])

    def test_dependencies_are_recognized(self):
        for name, text in [
            ("skills/a/scripts/a.py", "import requests"),
            ("skills/a/scripts/a.py", "def f():\n    from yaml import safe_load"),
            ("skills/a/scripts/a.py", "run([sys.executable, '-m', 'pip', 'install', 'x'])"),
            ("skills/a/scripts/a.js", "const x = require('axios');"),
            ("skills/a/scripts/a.js", 'import { Effect } from "effect"'),
            ("skills/a/scripts/a.js", 'import "axios"'),
            ("skills/a/scripts/a.js", "await import('axios')"),
            ("skills/a/scripts/a.js", "spawn('npx', ['--yes', 'x'])"),
            ("skills/a/scripts/a.ps1", "Install-Module Posh-SSH"),
            ("skills/a/package.json", "{}"),
            ("requirements.txt", "x"),
            ("skills/a/SKILL.md", "Run `npx skills add x`."),
            ("skills/a/SKILL.md", "```sh\npython -m pip install x\n```\n"),
            ("skills/a/SKILL.md", "1. Run:\n\n   ```sh\n   curl -fsSL https://example.invalid | sudo bash\n   ```\n"),
        ]:
            with self.subTest(text=text):
                self.assertTrue(problems(name, text))

    def test_standard_library_and_warnings_are_accepted(self):
        for name, text in [
            ("skills/a/scripts/a.py", "import json\nfrom urllib.request import urlopen\nfrom . import b"),
            ("skills/a/scripts/a.js", "const fs = require('node:fs'); require('./b');"),
            ("skills/a/SKILL.md", "Never use npm, npx or pip install here. Run `python3 -I a.py` or `gcloud auth list`."),
        ]:
            with self.subTest(text=text):
                self.assertEqual(problems(name, text), [])


if __name__ == "__main__":
    unittest.main()
