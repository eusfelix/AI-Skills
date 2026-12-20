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
    require(type(p) is dict and set(p) == {"nodes", "maintenance", "offline", "demand", "quorum"})
    nodes = p["nodes"]
    require(type(nodes) is dict and 2 <= len(nodes) <= 256)
    for host, node in nodes.items():
        label(host)
        require(type(node) is dict and set(node) == {"zone", "votes", "capacity"})
        label(node["zone"])
        number(node["capacity"])
        number(node["votes"])
    demand, quorum = number(p["demand"], 1), number(p["quorum"], 1)
    votes = sum(n["votes"] for n in nodes.values())
    require(votes // 2 < quorum <= votes, "Expected a fixed majority or stricter threshold")
    offline = names(p["offline"], set(nodes))
    planned = names(p["maintenance"], set(nodes))
    require(planned and planned.isdisjoint(offline), "Specify a nonempty online maintenance set")
    active = set(nodes) - offline - planned
    scenarios = [("maintenance", active)]
    scenarios.extend(("node/" + h, active - {h}) for h in sorted(active))
    for zone in sorted({nodes[h]["zone"] for h in active}):
        scenarios.append(("zone/" + zone, {h for h in active if nodes[h]["zone"] != zone}))
    results, blockers = {}, []
    for case, survivors in scenarios:
        vote_margin = sum(nodes[h]["votes"] for h in survivors) - quorum
        spare = sum(nodes[h]["capacity"] for h in survivors) - demand
        results[case] = {"vote_margin": vote_margin, "capacity_margin": spare}
        if vote_margin < 0 or spare < 0:
            blockers.append(case)
    return {"scenarios": results, "blockers": blockers,
            "warning": "Arithmetic only. Check actual voting rules, dependency health and load routing."}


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
