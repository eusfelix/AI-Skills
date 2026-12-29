#!/usr/bin/env python3
"""Create a minimal OpenCode skill scaffold, never overwrite an existing directory."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
from frontmatter import dump
from skill_lib import valid_name

LANGUAGES = "**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language."

SAVED_ACCESS = '**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.'

def create(name, parent, description, resources=(), slash=False, access=False):
    if not valid_name(name): raise ValueError('Invalid skill name; use lowercase words separated by single hyphens (1..64 characters).')
    if not isinstance(description, str) or not description.strip() or len(description) > 1024: raise ValueError('Supply a nonempty description of at most 1024 characters.')
    resources = tuple(dict.fromkeys(resources))
    if set(resources) - {'scripts', 'references', 'assets'}: raise ValueError('Resources may be scripts,references,assets only.')
    team_template = Path(__file__).resolve().parent.parent / 'references' / 'expert-team.md'
    team_text = team_template.read_text(encoding='utf-8')
    resources = tuple(dict.fromkeys((*resources, 'references')))
    root = Path(parent).expanduser().absolute() / name
    # This is the only creation target; an existing directory is never merged.
    root.mkdir(parents=True, exist_ok=False)
    front = {'name': name, 'description': description.strip()}
    if slash: front['metadata'] = {'opencode/slash': 'true'}
    title = name.replace('-', ' ').title()
    content = '---\n' + dump(front) + '\n---\n\n'
    content += f'# {title}\n\n' + LANGUAGES + '\n\n' + (SAVED_ACCESS + '\n\n' if access else '') + '[TODO: State the concrete outcome and relevant context.]\n\n'
    content += 'Use `safe-mode` for consequential actions and honor the selected session mode; respect runtime permissions.\n\n'
    content += '## Required expert team\n\nFollow [references/expert-team.md](references/expert-team.md) for every top-level invocation. The primary agent is manager and sole live executor; assigned child reviewers do not recursively delegate.\n\n[TODO: Assign a domain specialist and an independent verification/recovery specialist appropriate to this workflow.]\n\n'
    content += '## Workflow\n\n[TODO: Add decision points, essential steps, failure handling and observable completion. Remove unused sections.]\n'
    (root / 'SKILL.md').write_text(content, encoding='utf-8', newline='\n')
    for resource in resources: (root / resource).mkdir()
    (root / 'references' / 'expert-team.md').write_text(team_text, encoding='utf-8', newline='\n')
    if access:
        template = team_template.with_name('saved-access.md')
        (root / 'references' / 'saved-access.md').write_text(template.read_text(encoding='utf-8'), encoding='utf-8', newline='\n')
    return root

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('--path', required=True, help='Explicit staging parent directory')
    parser.add_argument('--description', required=True, help='Lead with user intent, symptoms and terms, then give a concrete example and selection boundary.')
    parser.add_argument('--resources', default='', help='Comma-separated scripts,references,assets')
    parser.add_argument('--slash', action='store_true', help='Add v1 slash metadata; OpenCode v2 uses @skill-id instead')
    parser.add_argument('--access', action='store_true', help='For a skill that logs in to something: look in secrets-vault and project-memory first')
    args = parser.parse_args(argv)
    try:
        root = create(args.name, args.path, args.description, [r.strip() for r in args.resources.split(',') if r.strip()], args.slash, args.access)
    except (OSError, ValueError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr); return 1
    print(f'Created scaffold: {root}\nComplete all TODO sections and validate before installation.')
    return 0

if __name__ == '__main__': raise SystemExit(main())
