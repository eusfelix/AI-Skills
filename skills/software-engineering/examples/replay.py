"""Run a fixed set of synthetic reservation scenarios, without external services."""

import argparse
import json

import candidate
import corrected


def run(api, steps):
    state = {"stock": 1, "receipts": []}
    pending = []
    replies = []
    for step in steps:
        if step == "finish":
            replies.append(pending.pop(0)())
        else:
            key, body = step
            pending.append(api.prepare(state, key, body))
    if pending:
        raise ValueError("Incomplete scenario")
    return replies, state["stock"], state["receipts"]


def exercise(api):
    first = ("A", {})
    one = ("A", {"quantity": 1})
    other = ("B", {})
    two = ("A", {"quantity": 2})
    created, replay = (201, 1), (200, 1)
    denied, invalid = (409, None), (400, None)
    ledger = [("A", 1)]
    cases = {
        "omitted": ([first, "finish"], ([created], 0, ledger)),
        "retry": ([first, "finish", one, "finish"], ([created, replay], 0, ledger)),
        "changed_payload": ([first, "finish", two, "finish"], ([created, denied], 0, ledger)),
        "retry_after_rejection": ([two, "finish", first, "finish"], ([denied, created], 0, ledger)),
        "same_key_overlap": ([first, one, "finish", "finish"], ([created, replay], 0, ledger)),
        "last_unit": ([first, other, "finish", "finish"], ([created, denied], 0, ledger)),
    }
    for name, value in [("zero", 0), ("null", None), ("false", False), ("true", True),
                        ("negative", -1), ("numeric_string", "1"), ("fraction", 0.5)]:
        cases[name] = ([("A", {"quantity": value}), "finish"], ([invalid], 1, []))
    failures = {}
    for name, (steps, expected) in cases.items():
        actual = run(api, steps)
        if actual != expected:
            failures[name] = {"expected": expected, "actual": actual}
    return {"cases": len(cases), "failures": failures}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", choices=("candidate", "corrected"))
    args = parser.parse_args()
    report = exercise(candidate if args.version == "candidate" else corrected)
    print(json.dumps(report, indent=2))
    raise SystemExit(int(bool(report["failures"])))
