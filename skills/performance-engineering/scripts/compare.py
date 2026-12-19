"""Compare two equal observation windows of request samples offline."""

import argparse
from collections import Counter
import csv
import io
import json
import math
from pathlib import Path


def summarize(rows, seconds, budget):
    counts = Counter(status for status, ms in rows)
    times = sorted(ms for status, ms in rows if status == "ok")
    n = len(times)
    good = sum(ms <= budget for ms in times)
    return {
        "attempts": len(rows), "successes": n, "errors": counts["error"],
        "timeouts": counts["timeout"], "failure_pct": round(100 * (len(rows) - n) / len(rows), 4),
        "attempts_per_s": len(rows) / seconds, "successes_per_s": n / seconds,
        "within_budget_pct_all_attempts": round(100 * good / len(rows), 4),
        "success_ms": {f"p{q}": times[(q * n - 1) // 100] if n else None for q in (50, 95, 99)},
        "successes_in_slowest_one_percent_floor": n // 100,
    }


def analyze(text):
    reader = csv.reader(io.StringIO(text), strict=True)
    if next(reader, []) != "window,seconds,budget_ms,status,elapsed_ms".split(","):
        raise ValueError("Unexpected columns or units")
    groups = {"before": [], "after": []}
    settings = None
    for line, row in enumerate(reader, 2):
        try:
            window, duration, target, status, elapsed = row
            seconds, budget, ms = map(float, (duration, target, elapsed))
            if not all(math.isfinite(x) for x in (seconds, budget, ms)):
                raise ValueError
            if seconds < 1 or budget <= 0 or ms < 0 or status not in ("ok", "timeout", "error"):
                raise ValueError
            if settings and settings != (seconds, budget):
                raise ValueError
            settings = (seconds, budget)
            groups[window].append((status, ms))
        except (ValueError, KeyError):
            raise ValueError(f"Invalid record or changed duration/budget at record {line}") from None
    if not all(groups.values()):
        raise ValueError("Both windows require samples")
    return {"seconds": seconds, "budget_ms": budget,
            **{name: summarize(rows, seconds, budget) for name, rows in groups.items()}}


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
    except (csv.Error, OSError, UnicodeError, RecursionError):
        parser.error("Cannot read a regular local UTF-8 input safely")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
