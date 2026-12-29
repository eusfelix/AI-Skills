#!/usr/bin/env python3
"""Validate skill sources and generate portable, model-independent distributions."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # A cache folder inside a skill would fail the build.
sys.path.insert(0, str(ROOT / "skills/skill-creator/scripts"))

from frontmatter import parse  # noqa: E402

SKILLS = ROOT / "skills"
INDEX = SKILLS / "index.json"
CATALOG = ROOT / "catalog.json"
PLUGIN = ROOT / "plugin.json"
CLAUDE_PLUGIN = ROOT / ".claude-plugin" / "plugin.json"
CLAUDE_MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
CODEX_MARKETPLACE = ROOT / ".agents" / "plugins" / "marketplace.json"
DIST = ROOT / "dist"
MARKER = ".ai-skills-generated"
ID_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
LINK_PATTERN = re.compile(r"\[[^\]\n]+\]\(([^\s)]+)\)")
ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata"}
CLIENT_PATHS = ("opencode/.opencode/skills", "claude/.claude/skills", "codex/.agents/skills")


def load_metadata(path):
    text = path.read_text(encoding="utf-8")
    parts = text.split("---\n", 2)
    if len(parts) != 3 or parts[0] or not parts[2].strip():
        raise ValueError(f"Invalid or empty skill frontmatter: {path}")
    metadata = parse(parts[1])
    if not isinstance(metadata, dict) or set(metadata) - ALLOWED_FIELDS:
        raise ValueError(f"Unsupported metadata fields: {path}")
    name = metadata.get("name")
    description = metadata.get("description")
    if not isinstance(name, str) or name != path.parent.name or len(name) > 64 or not ID_PATTERN.fullmatch(name):
        raise ValueError(f"Skill ID must match its directory: {path}")
    if not isinstance(description, str) or not 1 <= len(description.strip()) <= 1024:
        raise ValueError(f"Invalid description: {path}")
    return metadata


def skill_files(directory):
    if directory.is_symlink() or getattr(directory, "is_junction", lambda: False)():
        raise ValueError(f"Linked skill directory: {directory}")
    files = []
    # WindowsPath sorts case-insensitively. Hash files in Linux order on every client.
    for path in sorted(directory.rglob("*"), key=lambda item: item.relative_to(directory).parts):
        relative = path.relative_to(directory)
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ValueError(f"Linked file or directory: {path}")
        if any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
            raise ValueError(f"Unexpected hidden or cache path: {path}")
        if path.is_file():
            # Keep private databases and SQLite sidecars out of local builds, too.
            if path.name.casefold().startswith(("memory.sqlite3", "index.sqlite3")):
                raise ValueError(f"Private memory file in skill: {path}")
            with path.open("rb") as stream:
                if stream.read(64).startswith((b"SQLite format 3\0", b"# Project note\n\n## Revision", b"# Project memory v2\n")):
                    raise ValueError(f"Unexpected database or private note in skill: {path}")
            files.append(path)
            if path.suffix.lower() == ".md":
                for match in LINK_PATTERN.finditer(path.read_text(encoding="utf-8")):
                    link = urlsplit(match.group(1).strip("<>"))
                    if link.scheme or link.netloc or not link.path:
                        continue
                    target = (path.parent / unquote(link.path)).resolve()
                    if not target.is_relative_to(directory.resolve()) or not target.exists():
                        raise ValueError(f"Missing or nonportable link {match.group(1)} in {path}")
    return files


def discover():
    entries = []
    for directory in sorted(SKILLS.iterdir()):
        if not directory.is_dir():
            continue
        files = skill_files(directory)
        metadata = load_metadata(directory / "SKILL.md")
        digest = hashlib.sha256()
        for path in files:
            digest.update(path.relative_to(directory).as_posix().encode())
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
        entries.append((metadata, directory, files, digest.hexdigest()))
    if not entries:
        raise ValueError("No skill sources found")
    if not any(metadata["name"] == "safe-mode" for metadata, _, _, _ in entries):
        raise ValueError("The shared safe-mode skill is required by the domain skills")
    return entries


def manifest(entries):
    return {"skills": [{"name": metadata["name"], "version": digest, "files": [path.relative_to(directory).as_posix() for path in files]} for metadata, directory, files, digest in entries]}


def generic_catalog(entries):
    return {
        "schema_version": 1,
        "name": "ai-skills",
        "skills": [
            {
                "id": metadata["name"],
                "description": metadata["description"],
                "version": digest,
                "path": f"skills/{directory.name}/SKILL.md",
                "files": [path.relative_to(ROOT).as_posix() for path in files],
                "dependencies": [] if metadata["name"] == "safe-mode" else ["safe-mode"],
            }
            for metadata, directory, files, digest in entries
        ],
    }


def bundle_version(catalog):
    if not PLUGIN.exists():
        return "0.1.0"
    previous = json.loads(PLUGIN.read_text(encoding="utf-8"))["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", previous):
        raise ValueError(f"Invalid existing plugin version: {previous}")
    if CATALOG.exists() and json.loads(CATALOG.read_text(encoding="utf-8")) == catalog:
        return previous
    major, minor, patch = (int(value) for value in previous.split("."))
    return f"{major}.{minor}.{patch + 1}"


def catalogs(entries):
    catalog = generic_catalog(entries)
    version = bundle_version(catalog)
    description = "Portable workflows for research, engineering, analysis and safe operations."
    plugin = {"name": "ai-skills", "version": version, "description": description, "author": {"name": "AI Skills"}}
    return {
        INDEX: manifest(entries),
        CATALOG: catalog,
        PLUGIN: {"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", **plugin},
        CLAUDE_PLUGIN: plugin,
        CLAUDE_MARKETPLACE: {
            "name": "ai-skills",
            "description": description,
            "owner": {"name": "AI Skills"},
            "plugins": [{"name": plugin["name"], "source": "./", "description": description, "version": version}],
        },
        CODEX_MARKETPLACE: {
            "name": "ai-skills",
            "interface": {"displayName": "AI Skills"},
            "plugins": [{
                "name": plugin["name"],
                "source": {"source": "local", "path": "./"},
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Productivity",
            }],
        },
    }


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def create_archive(destination, directory, files):
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for path in files:
            name = f"{directory.name}/{path.relative_to(directory).as_posix()}"
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())


def build_distribution(entries):
    if DIST.is_symlink() or getattr(DIST, "is_junction", lambda: False)():
        raise ValueError("Refusing to replace a linked distribution directory")
    if DIST.exists() and not (DIST / MARKER).is_file():
        raise ValueError("Existing dist is not owned by this runner")
    with tempfile.TemporaryDirectory(prefix="ai-skills-build-", dir=ROOT) as temp:
        staged = Path(temp) / "dist"
        archives = staged / "archives"
        archives.mkdir(parents=True)
        (staged / MARKER).write_text("Generated by scripts/catalog.py\n", encoding="utf-8")
        for metadata, directory, files, _digest in entries:
            for client_path in CLIENT_PATHS:
                target = staged / client_path / metadata["name"]
                for path in files:
                    destination = target / path.relative_to(directory)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, destination)
            create_archive(archives / f"{metadata['name']}.zip", directory, files)
        previous = Path(temp) / "previous-dist"
        if DIST.exists():
            DIST.rename(previous)
        try:
            staged.rename(DIST)
        except OSError:
            if previous.exists():
                previous.rename(DIST)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "build"))
    args = parser.parse_args()
    entries = discover()
    expected = catalogs(entries)
    if args.command == "build":
        build_distribution(entries)
        for path, data in expected.items():
            write_json(path, data)
        print(f"Built {len(expected)} catalog and plugin manifests; distributed {len(entries)} skills")
    else:
        stale = [str(path.relative_to(ROOT)) for path, data in expected.items() if not path.is_file() or json.loads(path.read_text(encoding="utf-8")) != data]
        if stale:
            raise SystemExit(f"Catalogs are stale: {', '.join(stale)}. Run scripts/catalog.py build and review the diff.")
        print(f"Validated {len(entries)} skills and {len(expected)} catalog and plugin manifests")


if __name__ == "__main__":
    main()
