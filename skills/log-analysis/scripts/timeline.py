"""Build a UTC timeline from normalized local JSON Lines without printing raw fields."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re


def unique(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError
        record[key] = value
    return record


def analyze(text):
    events, invalid = [], []
    labels = {key: {} for key in ("source", "event", "trace")}
    counts = Counter()
    for line, raw in enumerate(text.split("\n"), 1):
        if not raw.strip():
            continue
        try:
            if len(raw) > 65536:
                raise ValueError
            record = json.loads(raw, object_pairs_hook=unique)
            stamp = record["time"]
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:[.][0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", stamp):
                raise ValueError
            utc = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc)
            fields = (record["source"], record["event"], record.get("trace"))
            if not all(isinstance(v, str) and v.strip() for v in fields[:2]):
                raise ValueError
            if fields[2] is not None and not (isinstance(fields[2], str) and fields[2].strip()):
                raise ValueError
        except (ValueError, TypeError, KeyError, OverflowError):
            invalid.append(line)
            continue
        item = {"line": line, "utc": utc.isoformat(timespec="microseconds")}
        for key, value in zip(labels, fields):
            mapping = labels[key]
            item[key] = None if value is None else mapping.setdefault(value, len(mapping) + 1)
        events.append(item)
        counts[item["event"]] += 1
    if not events:
        raise ValueError("No valid events with explicit offsets")
    events.sort(key=lambda item: item["utc"])
    return {"invalid_lines": invalid, "event_counts": dict(counts), "timeline": events}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if not args.file.is_file():
            raise ValueError("Expected a regular file")
        with args.file.open("rb") as stream:
            raw = stream.read(4194305)
        if len(raw) > 4194304:
            raise ValueError("Limit is 4 MiB")
        report = analyze(raw.decode("utf-8-sig"))
    except (OSError, UnicodeError, RecursionError):
        parser.error("Cannot read a regular local UTF-8 input safely")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
