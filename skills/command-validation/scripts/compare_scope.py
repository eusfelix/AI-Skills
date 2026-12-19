"""Compare supplied argument boundaries and scope. No command execution."""

import argparse
from itertools import zip_longest
import json
from pathlib import Path


FIELDS = ("host", "shell", "identity", "context", "cwd", "executable", "version")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def valid(value):
    return isinstance(value, str) and "\x00" not in value and value.isprintable()


def check(plan):
    if not isinstance(plan, dict) or set(plan) != set(FIELDS) | {"argv", "targets"}:
        raise ValueError
    if not all(valid(plan[k]) and plan[k].strip() for k in FIELDS):
        raise ValueError
    argv, targets = plan["argv"], plan["targets"]
    if not isinstance(argv, list) or not all(map(valid, argv)):
        raise ValueError
    if not isinstance(targets, list) or not targets:
        raise ValueError
    if not all(valid(t) and t.strip() and t == t.strip() for t in targets):
        raise ValueError
    if len(set(targets)) != len(targets):
        raise ValueError


def compare(raw):
    if len(raw) > 262144:
        raise ValueError
    pair = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(pair, dict) or set(pair) != {"expected", "observed"}:
        raise ValueError
    a, b = pair["expected"], pair["observed"]
    check(a)
    check(b)
    expected, observed = set(a["targets"]), set(b["targets"])
    args = zip_longest(a["argv"], b["argv"])
    return {
        "changed_fields": [k for k in FIELDS if a[k] != b[k]],
        "changed_argument_positions": [i for i, (x, y) in enumerate(args, 1) if x != y],
        "added_targets": len(observed - expected),
        "removed_targets": len(expected - observed),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", type=Path)
    path = parser.parse_args().snapshots
    try:
        if not path.is_file():
            raise ValueError
        with path.open("rb") as stream:
            report = compare(stream.read(262145))
    except (OSError, ValueError, RecursionError):
        parser.error("Invalid local snapshots. Check the schema, size and duplicate keys.")
    print(json.dumps(report, indent=2))
    return int(any(report.values()))


if __name__ == "__main__":
    raise SystemExit(main())
