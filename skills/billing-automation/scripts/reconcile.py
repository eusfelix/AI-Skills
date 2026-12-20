"""Reconcile one sanitized invoice against final movements offline, in minor units."""

import argparse
import json
from pathlib import Path
import re
import sys


class Invalid(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Invalid(reason)


def unique(pairs):
    check(len(pairs) == len(dict(pairs)), "duplicate-field")
    return dict(pairs)


def identifier(value):
    check(type(value) is str and re.fullmatch(r"[a-zA-Z0-9._-]{1,80}", value), "invalid-id")
    return value


def amount(value):
    check(type(value) is int and 0 <= value <= 10**15, "invalid-minor-units")
    return value


def reconcile(report):
    fields = {"account", "currency", "invoice"}
    check(type(report) is dict and report.keys() == fields | {"ledger_net", "events"},
          "invalid-report")
    identifier(report["account"])
    identifier(report["invoice"])
    check(type(report["currency"]) is str and re.fullmatch("[A-Z]{3}", report["currency"]),
          "invalid-currency")
    ledger = amount(report["ledger_net"])
    rows = report["events"]
    check(type(rows) is list and 1 <= len(rows) <= 10000, "invalid-event-count")

    deliveries, movements = {}, {}
    for row in rows:
        check(type(row) is dict and row.keys() == fields | {
            "event", "operation", "kind", "amount", "capture"
        }, "invalid-event")
        check(all(row[field] == report[field] for field in fields), "mixed-scope")
        event, key = identifier(row["event"]), identifier(row["operation"])
        kind = row["kind"]
        check(kind in ("capture", "refund"), "final-captures-and-refunds-only")
        value = amount(row["amount"])
        check(value > 0, "zero-movement")
        parent = row["capture"]
        if kind == "capture":
            check(parent is None, "unexpected-parent")
        else:
            identifier(parent)
        movement = (kind, value, parent)
        check(deliveries.setdefault(event, (key, movement)) == (key, movement), "event-conflict")
        check(movements.setdefault(key, movement) == movement, "operation-conflict")

    captured = {key: value for key, (kind, value, _) in movements.items() if kind == "capture"}
    refunded = {}
    for kind, value, parent in movements.values():
        if kind == "refund":
            check(parent in captured, "unmatched-refund")
            refunded[parent] = refunded.get(parent, 0) + value
            check(refunded[parent] <= captured[parent], "refund-exceeds-capture")

    net = sum(captured.values()) - sum(refunded.values())
    return {"currency": report["currency"], "captured": sum(captured.values()),
            "refunded": sum(refunded.values()), "net": net, "net_minus_ledger": net - ledger,
            "repeat_deliveries": len(rows) - len(deliveries),
            "additional_events_same_operation": len(deliveries) - len(movements),
            "amounts_match": net == ledger}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    path = parser.parse_args().fixture
    try:
        check(path.is_file(), "regular-file-required")
        with path.open("rb") as stream:
            raw = stream.read(4 * 1024**2 + 1)
        check(len(raw) <= 4 * 1024**2, "file-too-large")
        result = reconcile(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique))
    except Invalid as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    except (ValueError, OSError, RecursionError):
        print('{"error":"unreadable-fixture"}', file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["amounts_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
