"""Evaluate a synthetic JSON plan offline. No network access or system operations."""

import argparse
import json
from pathlib import Path
import re


def require(ok, message="Invalid plan"):
    if not ok:
        raise ValueError(message)


def number(n, minimum=0):
    require(type(n) is int and minimum <= n <= 10**12, "Invalid integer or units")
    return n


def label(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9._-]{1,60}", value), "Invalid ID")
    return value


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "Duplicate JSON field")
    return dict(pairs)


def names(items, known):
    require(type(items) is list)
    result = {label(x) for x in items}
    require(len(result) == len(items) and result <= known, "Unknown or duplicate dependency")
    return result


def evaluate(p):
    require(type(p) is dict and set(p) == {"rpo_min", "rto_min", "elapsed_min", "windows", "tasks"})
    rpo, rto, elapsed = (number(p[k]) for k in ("rpo_min", "rto_min", "elapsed_min"))
    windows, tasks = p["windows"], p["tasks"]
    require(type(windows) is dict and windows and type(tasks) is dict and 1 <= len(tasks) <= 200)
    common = [(0, 10**12)]
    for key, ranges in windows.items():
        label(key)
        require(type(ranges) is list and 1 <= len(ranges) <= 64)
        choices = []
        for pair in ranges:
            require(type(pair) is list and len(pair) == 2)
            lo, hi = map(number, pair)
            require(lo <= hi, "Reversed recovery interval")
            choices.append((lo, hi))
        merged = []
        for lo, hi in sorted(choices):
            if merged and lo <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(hi, merged[-1][1]))
            else:
                merged.append((lo, hi))
        common = [(max(a, c), min(b, d)) for a, b in common for c, d in merged
                  if max(a, c) <= min(b, d)]
        require(len(common) <= 1024, "Too many common windows")
    loss = min((a for a, _ in common), default=None)
    blockers = []
    if loss is None:
        blockers.append("No common verified recovery point")
    elif loss > rpo:
        blockers.append("Data loss exceeds RPO")
    pending, finish, paths = {}, {}, {}
    for key, task in tasks.items():
        label(key)
        require(type(task) is dict and set(task) == {"min", "after"})
        pending[key] = (number(task["min"], 1), names(task["after"], set(tasks)))
    while pending:
        ready = sorted(k for k, (_, deps) in pending.items() if deps <= finish.keys())
        require(ready, "Cyclic restore dependencies")
        for key in ready:
            duration, deps = pending.pop(key)
            parent = max(deps, key=lambda x: (finish[x], x), default=None)
            finish[key] = finish.get(parent, elapsed) + duration
            paths[key] = paths.get(parent, []) + [key]
    last = max(finish, key=lambda x: (finish[x], x))
    margin = rto - finish[last]
    if margin < 0:
        blockers.append("Even ideal parallelism exceeds RTO")
    return {"newest_common_age_min": loss, "critical_path": paths[last],
            "earliest_finish_min": finish[last], "optimistic_margin_min": margin,
            "serial_finish_min": elapsed + sum(t["min"] for t in tasks.values()),
            "blockers": blockers, "warning": "Arithmetic only. Verify consistency and time an isolated restore."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        with args.plan.open("rb") as stream:
            raw = stream.read(262145)
        require(len(raw) <= 262144, "Input exceeds 256 KiB")
        result = evaluate(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique))
    except (OSError, ValueError, RecursionError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["blockers"]))


if __name__ == "__main__":
    raise SystemExit(main())
