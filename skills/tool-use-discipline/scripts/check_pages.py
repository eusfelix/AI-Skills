"""Check a normalized snapshot-based cursor traversal without contacting a service."""

import argparse
import json
from pathlib import Path
import re


def analyze(data):
    if not isinstance(data, dict) or set(data) != {"total", "pages"}:
        raise ValueError
    total, pages = data["total"], data["pages"]
    if type(total) is not int or total < 0 or not isinstance(pages, list) or not pages:
        raise ValueError
    ids, cursors = set(), set()
    problems = []
    expected = None
    for pos, page in enumerate(pages, 1):
        if not isinstance(page, dict) or set(page) != {"snapshot", "cursor", "next", "ids"}:
            raise ValueError
        keys = page["ids"]
        if not label(page["snapshot"]) or not isinstance(keys, list) or not all(map(label, keys)):
            raise ValueError
        cursor, nxt = page["cursor"], page["next"]
        if any(c is not None and not label(c) for c in (cursor, nxt)):
            raise ValueError
        if page["snapshot"] != pages[0]["snapshot"]:
            problems.append([pos, "snapshot_changed"])
        if cursor != expected or (pos > 1 and expected is None):
            problems.append([pos, "broken_chain"])
        cursors.add(cursor)
        if nxt is not None and nxt in cursors:
            problems.append([pos, "cursor_loop"])
        if len(set(keys)) != len(keys) or not ids.isdisjoint(keys):
            problems.append([pos, "duplicate_id"])
        ids.update(keys)
        expected = nxt
    if expected is not None:
        problems.append([len(pages), "unfinished"])
    if len(ids) != total:
        problems.append([None, "total_mismatch"])
    return {"incomplete": bool(problems), "unique_ids": len(ids), "problems": problems}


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
