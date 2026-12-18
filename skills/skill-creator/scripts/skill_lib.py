"""Shared non-mutating validation and safe file enumeration for OpenCode skills."""
from __future__ import annotations

import ast
import os
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

try:
    import yaml
except ImportError:
    raise SystemExit('PyYAML is required. Use a Python environment with PyYAML; no files were changed.')

NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
FIELDS = {'name', 'description', 'license', 'compatibility', 'metadata', 'disable-model-invocation'}
SKIP_DIRS = {'.git', '.hg', '.svn', '__pycache__', 'node_modules', '.venv', 'venv', '.pytest_cache'}
LINK = re.compile(r'\[[^\]\n]*\]\((<[^>\n]+>|[^\s)]+)(?:\s+["\'][^\n]*["\'])?\)')

class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently selecting their last value."""

def unique_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in mapping
        except TypeError:
            raise ValueError('YAML mapping keys must be scalar values.')
        if duplicate:
            raise ValueError(f'Duplicate YAML key at line {key_node.start_mark.line + 1}.')
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping

UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)

def valid_name(name):
    return isinstance(name, str) and 1 <= len(name) <= 64 and NAME.fullmatch(name) is not None

def linked(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()

def collect_files(root):
    root = Path(root).expanduser().absolute()
    if not root.is_dir():
        raise ValueError('Skill directory does not exist.')
    if linked(root):
        raise ValueError('Skill root must not be a symlink/junction.')
    files = []
    def fail_scan(error): raise error
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=fail_scan):
        current = Path(directory)
        for name in list(dirs):
            item = current / name
            if linked(item):
                raise ValueError(f'Linked directory is not portable: {item.relative_to(root)}')
            if name in SKIP_DIRS:
                dirs.remove(name)
        for name in names:
            item = current / name
            if linked(item):
                raise ValueError(f'Linked file is not portable: {item.relative_to(root)}')
            if name.endswith(('.pyc', '.pyo')) or name in {'.DS_Store', 'Thumbs.db'}:
                continue
            if name == '.env' or (name.startswith('.env.') and name not in {'.env.example', '.env.template'}):
                raise ValueError(f'Environment file must not be bundled: {item.relative_to(root)}')
            if not item.is_file():
                raise ValueError(f'Nonregular file is not portable: {item.relative_to(root)}')
            if item.suffix.lower() in {'.pem', '.key', '.pfx', '.p12', '.log'}:
                raise ValueError(f'Potential secret or runtime artifact: {item.relative_to(root)}')
            files.append(item)
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())

def prose_lines(text):
    """Exclude fenced examples from scaffold detection and link inspection."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        match = re.match(r'^\s{0,3}(`{3,}|~{3,})(.*)$', line)
        if match:
            marker, rest = match.groups()
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not rest.strip():
                fence = None
            continue
        if fence is None:
            yield number, line

def validate(root):
    root = Path(root).expanduser().absolute()
    errors, warnings = [], []
    report = {'root': str(root), 'name': None, 'errors': errors, 'warnings': warnings, 'files': 0}
    def error(message): errors.append(message)
    try:
        files = collect_files(root)
    except (OSError, ValueError) as exc:
        error(str(exc)); return report
    report['files'] = len(files)
    # Exact casing matters when a skill is moved from Windows to Linux.
    if 'SKILL.md' not in {p.name for p in files if p.parent == root}:
        error('Missing exact-case SKILL.md in the skill root.'); return report
    skill = root / 'SKILL.md'
    try:
        text = skill.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        error('SKILL.md must be readable UTF-8.'); return report
    match = re.match(r'\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)', text, re.S)
    if not match:
        error('SKILL.md must start with --- YAML frontmatter (UTF-8 without BOM).'); return report
    try:
        front = yaml.load(match.group(1), Loader=UniqueLoader)
    except (yaml.YAMLError, ValueError, TypeError):
        error('Invalid YAML or duplicate keys in frontmatter.'); return report
    if not isinstance(front, dict):
        error('Frontmatter must be a mapping.'); return report
    name = front.get('name')
    report['name'] = name if isinstance(name, str) else None
    if not valid_name(name): error('name must be 1..64 lowercase alphanumeric characters with single hyphens.')
    elif name != root.name: error('name must match the containing directory exactly.')
    description = front.get('description')
    if not isinstance(description, str) or not description.strip() or len(description) > 1024:
        error('description must be a nonempty string of at most 1024 characters.')
    unknown = [str(k) for k in front if k not in FIELDS]
    if unknown: error('Unsupported top-level fields: ' + ', '.join(sorted(unknown)))
    for key in ('license', 'compatibility'):
        if key in front and (not isinstance(front[key], str) or not front[key].strip()): error(f'{key} must be a nonempty string.')
    if 'disable-model-invocation' in front and not isinstance(front['disable-model-invocation'], bool):
        error('disable-model-invocation must be a YAML boolean.')
    meta = front.get('metadata', {})
    if not isinstance(meta, dict): error('metadata must be a string-to-string mapping.')
    else:
        for key, value in meta.items():
            if not isinstance(key, str): error('metadata keys must be strings.'); continue
            if isinstance(value, bool) and key in {'opencode/slash', 'opencode/autoinvoke'}:
                warnings.append(f'Quote {key} as a string for portability.')
            elif not isinstance(value, str): error(f'metadata.{key} must be a string.')
            elif key in {'opencode/slash', 'opencode/autoinvoke'} and value not in {'true', 'false'}:
                error(f'metadata.{key} must be "true" or "false".')
    body = text[match.end():]
    if not body.strip(): error('The skill body is empty.')
    if len(body.split()) > 1200: warnings.append('Entrypoint exceeds 1200 words; consider conditional references where useful.')
    for item in files:
        relative = item.relative_to(root).as_posix()
        if item.suffix == '.py':
            try: ast.parse(item.read_bytes(), filename=relative)
            except (SyntaxError, UnicodeError, OSError): error(f'Python syntax/read error: {relative}')
        if item.suffix.lower() != '.md': continue
        try: content = item.read_text(encoding='utf-8')
        except (OSError, UnicodeError): error(f'Markdown must be readable UTF-8: {relative}'); continue
        for number, line in prose_lines(content):
            if re.search(r'\[(?:TODO|INSERT|REPLACE|TBD)(?:\b|:)', line, re.I):
                error(f'Unfinished scaffold: {relative}:{number}')
            for link in LINK.finditer(line):
                target = link.group(1).strip('<>')
                if re.match(r'^[A-Za-z]:[\\/]', target) or target.startswith(('\\', '/')):
                    error(f'Nonportable absolute local link: {relative}:{number}'); continue
                try: parsed = urlsplit(target)
                except ValueError:
                    error(f'Malformed link URL: {relative}:{number}'); continue
                if parsed.scheme == 'file':
                    error(f'Nonportable file URI: {relative}:{number}'); continue
                if parsed.scheme or not parsed.path: continue
                resolved = (item.parent / unquote(parsed.path)).resolve()
                if not resolved.is_relative_to(root.resolve()):
                    error(f'Local link escapes skill root: {relative}:{number}'); continue
                if not resolved.exists(): error(f'Missing local link target: {relative}:{number}')
                else:
                    lexical = Path(os.path.normpath(item.parent / unquote(parsed.path)))
                    try: components = lexical.relative_to(root).parts
                    except ValueError: components = ()
                    current = root
                    for component in components:
                        if component not in {child.name for child in current.iterdir()}:
                            error(f'Local link casing is not portable: {relative}:{number}'); break
                        current /= component
    return report

def passed(report, strict=False):
    return not report['errors'] and (not strict or not report['warnings'])
