#!/usr/bin/env python3
"""Offline regression checks; creates fixtures only in a temporary directory."""
from __future__ import annotations
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from frontmatter import dump, parse
from init_skill import create, main as init_main
from package_skill import package, main as package_main
from skill_lib import collect_files, passed, validate
from validate_skill import main as validate_main

class SkillToolsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='opencode-skill-tools-', dir=os.environ.get('SKILL_CREATOR_TEST_TMP'))
        self.base = Path(self.temp.name)
        self.root = self.base / 'example-skill'
        self.root.mkdir()
        self.write()

    def tearDown(self): self.temp.cleanup()

    def write(self, front=None, body='# Example\n\nInspect supplied input and return the requested summary.\n'):
        front = front or 'name: example-skill\ndescription: Summarize supplied project notes.'
        (self.root / 'SKILL.md').write_text('---\n' + front + '\n---\n\n' + body, encoding='utf-8')

    def errors(self): return validate(self.root)['errors']

    def test_valid_minimal_skill(self): self.assertTrue(passed(validate(self.root)))

    def test_valid_block_yaml_and_optional_fields(self):
        self.write('name: example-skill\ndescription: >-\n  Summarize supplied notes\n  for the requested project.\nlicense: MIT\ncompatibility: opencode\nmetadata:\n  audience: developers\n  opencode/slash: "true"')
        self.assertTrue(passed(validate(self.root), strict=True))

    def test_invalid_name(self):
        self.write('name: Example--skill\ndescription: Summarize notes.')
        self.assertTrue(any('name must be' in e for e in self.errors()))

    def test_name_directory_mismatch(self):
        self.write('name: another-skill\ndescription: Summarize notes.')
        self.assertTrue(any('containing directory' in e for e in self.errors()))

    def test_description_constraints(self):
        for value in ['""', '123', 'x' * 1025]:
            self.write('name: example-skill\ndescription: ' + value)
            self.assertTrue(any('description' in e for e in self.errors()))

    def test_duplicate_top_level_yaml_is_rejected(self):
        self.write('name: example-skill\ndescription: First\ndescription: Second')
        self.assertTrue(any('duplicate' in e for e in self.errors()))

    def test_duplicate_nested_yaml_is_rejected(self):
        self.write('name: example-skill\ndescription: Notes\nmetadata:\n  a: first\n  a: second')
        self.assertTrue(any('duplicate' in e for e in self.errors()))

    def test_invalid_yaml(self):
        self.write('name: [broken\ndescription: Notes')
        self.assertTrue(any('YAML' in e for e in self.errors()))

    def test_frontmatter_reads_text_exactly_or_refuses(self):
        good = {'a: "x: \\"y\\" # z"  # note': 'x: "y" # z', "a: 'it''s'": "it's", 'a: plain text # note': 'plain text',
                'a: http://x/#y': 'http://x/#y', 'a: >\n  one\n  two\n\n  three\n': 'one two\nthree\n',
                'a: |-\n  one\n    two\n': 'one\n  two', 'a: true': True, 'a:': None, 'a:\n  b: "c"': {'b': 'c'}}
        for text, value in good.items():
            with self.subTest(text=text): self.assertEqual(parse(text), {'a': value})
        for text in ['a: b: c', 'a: [b]', 'a: {b: c}', 'a: &x b', 'a: *x', 'a: !!str b', 'a: "b', 'a: "b" c', 'a: yes',
                     'a: b\n  c', 'a:\n  - b', 'a:\n  b:\n    c: d', 'a:\n\tb: c', '- a', 'a']:
            with self.subTest(text=text), self.assertRaises(ValueError): parse(text)

    def test_frontmatter_written_text_is_read_back(self):
        values = {'name': 'sample', 'description': 'Say "x: y" # „ț”\nand \\ more', 'metadata': {'opencode/slash': 'true'}}
        self.assertEqual(parse(dump(values)), values)

    def test_bom_rejected_crlf_supported(self):
        file = self.root / 'SKILL.md'
        original = file.read_text(encoding='utf-8')
        file.write_bytes(original.replace('\n', '\r\n').encode('utf-8'))
        self.assertTrue(passed(validate(self.root)))
        file.write_text('\ufeff' + original, encoding='utf-8')
        self.assertTrue(any('without BOM' in e for e in self.errors()))

    def test_exact_skill_filename_required(self):
        (self.root / 'SKILL.md').rename(self.root / 'skill.md')
        self.assertTrue(any('exact-case' in e for e in self.errors()))

    def test_unknown_frontmatter_rejected(self):
        self.write('name: example-skill\ndescription: Notes\ntools: all')
        self.assertTrue(any('Unsupported' in e for e in self.errors()))

    def test_metadata_requires_string_values(self):
        self.write('name: example-skill\ndescription: Notes\nmetadata:\n  audience: 123')
        self.assertTrue(any('must be a string' in e for e in self.errors()))

    def test_boolean_opencode_metadata_warns_and_strict_fails(self):
        self.write('name: example-skill\ndescription: Notes\nmetadata:\n  opencode/slash: true')
        result = validate(self.root)
        self.assertTrue(passed(result)); self.assertFalse(passed(result, strict=True))

    def test_invalid_invocation_metadata_fails(self):
        self.write('name: example-skill\ndescription: Notes\nmetadata:\n  opencode/autoinvoke: "sometimes"')
        self.assertTrue(self.errors())

    def test_v2_native_model_invocation_boolean(self):
        self.write('name: example-skill\ndescription: Notes\ndisable-model-invocation: true')
        self.assertTrue(passed(validate(self.root), strict=True))
        self.write('name: example-skill\ndescription: Notes\ndisable-model-invocation: "true"')
        self.assertTrue(any('YAML boolean' in e for e in self.errors()))

    def test_empty_body_rejected(self):
        self.write(body='')
        self.assertTrue(any('body is empty' in e for e in self.errors()))

    def test_unfinished_scaffold_fails_but_documented_example_is_allowed(self):
        self.write(body='# Example\n[TODO: Finish this.]\n')
        self.assertTrue(any('scaffold' in e for e in self.errors()))
        self.write(body='# Example\n\nDocumented pattern:\n```markdown\n[TODO: illustrative text]\n```\n')
        self.assertTrue(passed(validate(self.root)))

    def test_missing_inline_reference_fails(self):
        self.write(body='# Example\n[Read details](references/missing.md)\n')
        self.assertTrue(any('Missing local' in e for e in self.errors()))

    def test_links_can_use_spaces_unicode_and_fragments(self):
        reference = self.root / 'references' / 'ghid română.md'
        reference.parent.mkdir(); reference.write_text('# Detalii\n', encoding='utf-8')
        self.write(body='# Example\n[Details](<references/ghid română.md#detalii>)\n[Encoded](references/ghid%20rom%C3%A2n%C4%83.md)\n[Web](https://example.com/guide)\n')
        self.assertTrue(passed(validate(self.root)), self.errors())

    def test_link_outside_skill_fails_even_when_target_exists(self):
        (self.base / 'external.md').write_text('outside', encoding='utf-8')
        self.write(body='# Example\n[Outside](../external.md)\n')
        self.assertTrue(any('escapes' in e for e in self.errors()))

    def test_absolute_local_link_fails(self):
        self.write(body='# Example\n[Absolute](C:/private/data.md)\n')
        self.assertTrue(any('absolute' in e for e in self.errors()))

    def test_malformed_url_and_file_uri_report_errors(self):
        self.write(body='# Example\n[Bad](http://[broken)\n[File](file:///private/data.md)\n')
        errors = self.errors()
        self.assertTrue(any('Malformed' in e for e in errors)); self.assertTrue(any('file URI' in e for e in errors))

    def test_reference_case_must_be_portable(self):
        (self.root / 'Details.md').write_text('# Details\n', encoding='utf-8')
        self.write(body='# Example\n[Details](details.md)\n')
        self.assertTrue(self.errors())

    def test_scan_errors_are_not_silently_ignored(self):
        with patch('skill_lib.os.walk', side_effect=PermissionError('fixture access denied')):
            self.assertTrue(any('access denied' in e for e in self.errors()))

    def test_python_syntax_checked_without_execution(self):
        scripts = self.root / 'scripts'; scripts.mkdir()
        (scripts / 'broken.py').write_text('def broken(:\n', encoding='utf-8')
        self.assertTrue(any('Python syntax' in e for e in self.errors()))
        marker = self.base / 'must-not-be-created.txt'
        (scripts / 'broken.py').write_text('from pathlib import Path\nPath(' + repr(str(marker)) + ').write_text("unsafe")\n', encoding='utf-8')
        self.assertTrue(passed(validate(self.root))); self.assertFalse(marker.exists())

    def test_environment_files_rejected(self):
        (self.root / '.env').write_text('TOKEN=synthetic', encoding='utf-8')
        self.assertTrue(any('Environment file' in e for e in self.errors()))

    def test_linked_resources_are_rejected(self):
        target = self.root / 'linked.txt'; target.write_text('fixture', encoding='utf-8')
        # Exercise the path guard without requiring OS symlink creation privileges.
        with patch('skill_lib.linked', side_effect=lambda p: p.name == 'linked.txt'):
            self.assertTrue(any('Linked file' in e for e in self.errors()))

    def test_cache_and_version_control_files_excluded(self):
        for folder in ['.git', '__pycache__', 'node_modules']:
            (self.root / folder).mkdir(); (self.root / folder / 'noise.txt').write_text('noise', encoding='utf-8')
        names = [p.relative_to(self.root).as_posix() for p in collect_files(self.root)]
        self.assertEqual(names, ['SKILL.md'])

    def test_initializer_creates_only_requested_resources_and_needs_completion(self):
        created = create('new-skill', self.base, 'Create reports: monthly summaries.', ['scripts', 'references'], slash=True)
        self.assertTrue((created / 'scripts').is_dir()); self.assertFalse((created / 'assets').exists())
        self.assertTrue(any('scaffold' in e for e in validate(created)['errors']))

    def test_initializer_refuses_overwriting(self):
        before = (self.root / 'SKILL.md').read_bytes()
        with self.assertRaises(FileExistsError): create('example-skill', self.base, 'Different description')
        self.assertEqual((self.root / 'SKILL.md').read_bytes(), before)

    def test_initializer_checks_inputs_before_creating(self):
        for name, description, resources in [('Bad', 'Notes', []), ('valid', '', []), ('valid', 'Notes', ['unknown'])]:
            with self.assertRaises(ValueError): create(name, self.base, description, resources)
        self.assertFalse((self.base / 'valid').exists())

    def test_initializer_bundles_team_contract_without_optional_resources(self):
        root = create('team-example', self.base, 'Handle the requested example workflow.')
        team = root / 'references' / 'expert-team.md'
        source = Path(__file__).resolve().parent.parent / 'references' / 'expert-team.md'
        self.assertEqual(team.read_bytes(), source.read_bytes())
        self.assertFalse((root / 'scripts').exists()); self.assertFalse((root / 'assets').exists())
        self.assertFalse(any('Missing local link' in e for e in validate(root)['errors']))

    def test_package_is_deterministic_and_portable(self):
        first, second = self.base / 'first.zip', self.base / 'second.zip'
        package(self.root, first); package(self.root, second)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        with zipfile.ZipFile(first) as archive:
            self.assertEqual(archive.namelist(), ['example-skill/SKILL.md'])
            self.assertEqual(archive.read('example-skill/SKILL.md'), (self.root / 'SKILL.md').read_bytes())

    def test_package_refuses_existing_archive(self):
        output = self.base / 'existing.zip'; output.write_bytes(b'preserve existing file')
        with self.assertRaises(FileExistsError): package(self.root, output)
        self.assertEqual(output.read_bytes(), b'preserve existing file')

    def test_package_refuses_invalid_skill_and_output_inside_skill(self):
        self.write(body='[TODO: finish]\n')
        with self.assertRaises(ValueError): package(self.root, self.base / 'invalid.zip')
        self.assertFalse((self.base / 'invalid.zip').exists())
        self.write()
        with self.assertRaises(ValueError): package(self.root, self.root / 'recursive.zip')

    def test_cli_exit_codes_and_machine_readable_output(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(validate_main([str(self.root), '--json']), 0)
        import json
        self.assertTrue(json.loads(out.getvalue())['valid'])
        self.write(body='[TODO: finish]\n')
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(validate_main([str(self.root)]), 1)
        with contextlib.redirect_stderr(io.StringIO()): self.assertEqual(package_main([str(self.root), '--output', str(self.base / 'bad.zip')]), 1)
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(init_main(['cli-skill', '--path', str(self.base), '--description', 'Create a test workflow.']), 0)

if __name__ == '__main__': unittest.main(verbosity=2)
