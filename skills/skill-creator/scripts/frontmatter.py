"""Read the small YAML subset that skill frontmatter needs, using only the standard library.

Supported: `key: value` with plain or quoted text, folded (>) and literal (|) blocks, and one level
of nested keys for metadata. Anything else is an error, so an unusual header is never misread.
"""
from __future__ import annotations

import json
import re

KEY = re.compile(r'([A-Za-z0-9_][A-Za-z0-9_./-]*):(?:[ \t]+(.*))?\Z')
BLOCK = re.compile(r'([>|])([+-]?)\Z')
CONSTANTS = {'true': True, 'false': False, 'null': None, '~': None}
NUMBER = re.compile(r'[-+]?(?:\.[0-9]+|[0-9][0-9_]*(?:\.[0-9]*)?(?:[eE][-+]?[0-9]+)?|0x[0-9a-fA-F_]+|0o[0-7]+|\.inf)\Z', re.I)
DATE = re.compile(r'\d{4}-\d{1,2}-\d{1,2}(?:[Tt ].*)?\Z')


def scalar(text, line):
    text = text.strip()
    if text.startswith('"'):
        match = re.match(r'("(?:[^"\\]|\\.)*")(?:\s+#.*)?\Z', text)
        try:
            return json.loads(match.group(1))
        except (AttributeError, ValueError):
            raise ValueError(f'Invalid double-quoted text at line {line}.') from None
    if text.startswith("'"):
        match = re.match(r"'((?:[^']|'')*)'(?:\s+#.*)?\Z", text)
        if not match:
            raise ValueError(f'Invalid single-quoted text at line {line}.')
        return match.group(1).replace("''", "'")
    text = re.split(r'(?:\A|\s)#', text, maxsplit=1)[0].rstrip()
    if text == '':
        return None
    if text[0] in '[]{},&*!|>%@`' or re.match(r'[-?:](?:\s|\Z)', text) or re.search(r':(?:\s|\Z)', text):
        raise ValueError(f'Put the value in double quotes at line {line}.')
    if text.lower() in CONSTANTS:
        return CONSTANTS[text.lower()]
    if text.lower() in {'yes', 'no', 'on', 'off'}:  # Booleans in YAML 1.1, text in 1.2.
        raise ValueError(f'Put the value in double quotes at line {line}.')
    if NUMBER.match(text) or DATE.match(text):
        return 0  # Never text. Callers only need to know that the type is wrong.
    return text


def indent(line):
    return len(line) - len(line.lstrip(' '))


def block(style, chomp, lines):
    """Join an indented block the way YAML does, for blocks without deeper indentation."""
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return ''
    width = indent(next(line for line in lines if line.strip()))
    rows = [line[width:] if line.strip() else '' for line in lines]
    if any(line.strip() and indent(line) < width for line in lines):
        raise ValueError('Inconsistent indentation in a text block.')
    if style == '|':
        text = '\n'.join(rows)
    else:
        if any(row.startswith((' ', '\t')) for row in rows):
            raise ValueError('Deeper indentation is not supported in a folded text block.')
        text = re.sub(r'\n+', lambda gap: '\n' * (len(gap.group()) - 1) or ' ', '\n'.join(rows))
    return text if chomp == '-' else text + '\n'


def mapping(lines, first, nested):
    result = {}
    position = 0
    while position < len(lines):
        raw, number = lines[position], first + position
        position += 1
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        match = KEY.match(raw.rstrip())
        if not match:
            raise ValueError(f'Expected "key: value" at line {number}.')
        key, value = match.group(1), (match.group(2) or '').strip()
        if scalar(key, number) != key:
            raise ValueError(f'Keys must be text at line {number}.')
        if key in result:
            raise ValueError(f'Duplicate YAML key at line {number}.')
        start = position
        while position < len(lines) and (not lines[position].strip() or lines[position].startswith(' ')):
            position += 1
        children = lines[start:position]
        style = BLOCK.match(re.sub(r'\s+#.*', '', value))
        if style:
            result[key] = block(*style.groups(), children)
            continue
        filled = [line for line in children if line.strip() and not line.lstrip().startswith('#')]
        if not filled:
            result[key] = scalar(value, number)
        elif value or nested:
            raise ValueError(f'Put the whole value on one line in double quotes at line {number}.')
        else:
            width = indent(filled[0])
            if any(line.strip() and indent(line) < width for line in filled):
                raise ValueError(f'Inconsistent indentation after line {number}.')
            result[key] = mapping([line[width:] if line in filled else '' for line in children], start + first, True)
    return result


def parse(text):
    """Return the mapping between the --- lines. Raise ValueError when it is not in the subset."""
    if '\t' in re.sub(r'(?m)(?<=\S).*$', '', text):
        raise ValueError('Use spaces for indentation.')
    return mapping(text.replace('\r\n', '\n').split('\n'), 1, False)


def dump(values):
    """Write text values, and one level of nested text values, as frontmatter lines."""
    lines = []
    for key, value in values.items():
        if isinstance(value, dict):
            lines += [f'{key}:', *(f'  {name}: {json.dumps(item, ensure_ascii=False)}' for name, item in value.items())]
        else:
            lines.append(f'{key}: {value if KEY.match(f"{value}:") and scalar(value, 0) == value else json.dumps(value, ensure_ascii=False)}')
    return '\n'.join(lines)
