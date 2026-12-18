#!/usr/bin/env python3
"""Check a portable OpenCode authoring profile, stricter than v2 runtime discovery."""
import argparse
import json
from skill_lib import passed, validate

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--strict', action='store_true', help='Treat warnings as a failed check')
    args = parser.parse_args(argv)
    report = validate(args.path)
    report['valid'] = passed(report, args.strict)
    if args.json: print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(('VALID' if report['valid'] else 'INVALID') + f": {report['root']} ({report['files']} files)")
        for category in ('errors', 'warnings'):
            for message in report[category]: print(f'{category.upper()}: {message}')
    return 0 if report['valid'] else 1

if __name__ == '__main__': raise SystemExit(main())
