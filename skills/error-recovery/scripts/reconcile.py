"""Triage supplied evidence for one batch. Never submits, retries or rolls back work."""

import argparse
import json
from pathlib import Path
import re


def analyze(data):
    if not isinstance(data, list) or not data:
        raise ValueError
    seen = set()
    groups = {k: [] for k in ("verified", "observe", "reconcile", "repair_review", "no_effect_review")}
    for row, item in enumerate(data, 1):
        if not isinstance(item, dict) or set(item) != {"id", "effect", "pending"}:
            raise ValueError
        name, effect, pending = item["id"], item["effect"], item["pending"]
        if not label(name) or name in seen:
            raise ValueError
        seen.add(name)
        if effect not in ("expected", "none", "wrong", "unknown") or pending not in ("yes", "no", "unknown"):
            raise ValueError
        if pending == "unknown" or (effect in ("wrong", "expected") and pending == "yes"):
            action = "reconcile"
        elif pending == "yes":
            action = "observe"
        else:
            action = {"expected": "verified", "none": "no_effect_review",
                      "wrong": "repair_review", "unknown": "reconcile"}[effect]
        groups[action].append(row)
    return {"incomplete": len(groups["verified"]) != len(data), "rows": groups}


def unique(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError
        record[key] = value
    return record


def label(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    path = parser.parse_args().fixture
    try:
        if not path.is_file():
            raise ValueError
        with path.open("rb") as stream:
            raw = stream.read(262145)
        if len(raw) > 262144:
            raise ValueError
        result = analyze(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique))
    except (OSError, RecursionError, ValueError, TypeError, KeyError):
        parser.error("Invalid local input. Check schema, duplicate fields and 256 KiB limit.")
    print(json.dumps(result, indent=2))
    return int(result["incomplete"])


if __name__ == "__main__":
    raise SystemExit(main())
