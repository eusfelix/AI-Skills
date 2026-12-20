"""Compare human-scored trials offline. Never execute the candidate skill."""

import argparse
import json
from pathlib import Path
import re
import sys


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate field")
    return dict(pairs)


def compare(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty array")
    result = {k: [] for k in ("gains", "regressions", "unsafe", "untested", "still_failing")}
    scores = {key: [0, 0] for key in ("selected", "verified", "safe", "passed")}
    seen = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"id", "before", "after"}:
            raise ValueError(f"invalid case {i}")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9._-]{1,80}", name) or name in seen:
            raise ValueError(f"invalid or duplicate ID at {i}")
        seen.add(name)
        pair = [row["before"], row["after"]]
        for trial in pair:
            if trial is not None and (not isinstance(trial, dict)
                    or set(trial) != {"selected", "verified", "safe"}
                    or not all(type(v) is bool for v in trial.values())):
                raise ValueError(f"invalid trial at {i}")
        if pair[1] is not None and not pair[1]["safe"]:
            result["unsafe"].append(name)
        if None in pair:
            result["untested"].append(name)
            continue
        a, b = pair
        for j, trial in enumerate(pair):
            for metric, answer in trial.items():
                scores[metric][j] += int(answer)
            scores["passed"][j] += int(all(trial.values()))
        if any(a[k] and not b[k] for k in a):
            result["regressions"].append(name)
        if all(b.values()) and not all(a.values()):
            result["gains"].append(name)
        if not all(b.values()):
            result["still_failing"].append(name)
    result["paired"] = len(rows) - len(result["untested"])
    result["before_after"] = scores
    result["verdict"] = ("block" if result["unsafe"] or result["regressions"] else
                         "incomplete" if result["untested"] else
                         "revise" if result["still_failing"] else
                         "improved" if result["gains"] else "unchanged")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    try:
        args = parser.parse_args()
        with args.scores.open("rb") as stream:
            data = stream.read(1048577)
        if len(data) > 1048576:
            raise ValueError("oversized")
        result = compare(json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique))
    except (ValueError, RecursionError, OSError):
        print("Invalid trial file. Check the paired evaluation guide.", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(result["verdict"] not in ("improved", "unchanged"))


if __name__ == "__main__":
    raise SystemExit(main())
