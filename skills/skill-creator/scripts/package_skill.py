#!/usr/bin/env python3
"""Validate and build a portable ZIP; never overwrite an output archive."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
import zipfile
from skill_lib import collect_files, passed, validate

def package(root, output):
    root, output = Path(root).expanduser().absolute(), Path(output).expanduser().absolute()
    if output.resolve().is_relative_to(root.resolve()): raise ValueError('Archive output must be outside the skill directory.')
    report = validate(root)
    if not passed(report): raise ValueError('Validation failed: ' + '; '.join(report['errors']))
    files = collect_files(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Hold the destination exclusively before writing; a concurrent archive is not overwritten.
    with output.open('xb') as handle:
        try:
            with zipfile.ZipFile(handle, 'w', zipfile.ZIP_DEFLATED) as archive:
                for item in files:
                    relative = Path(root.name) / item.relative_to(root)
                    info = zipfile.ZipInfo(relative.as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    mode = 0o755 if item.stat().st_mode & 0o111 else 0o644
                    info.external_attr = (0o100000 | mode) << 16
                    archive.writestr(info, item.read_bytes())
        except Exception:
            # The exclusively created file belongs to this operation; remove only this partial output.
            handle.close()
            output.unlink()
            raise
    return report, len(files)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path')
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    try: report, count = package(args.path, args.output)
    except (OSError, ValueError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr); return 1
    print(f'Packaged {count} files: {Path(args.output).absolute()}')
    for warning in report['warnings']: print('WARNING: ' + warning)
    return 0

if __name__ == '__main__': raise SystemExit(main())
