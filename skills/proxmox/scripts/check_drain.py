"""Check one proposed node evacuation offline. Never contacts a cluster."""

import argparse
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(n, label, minimum=0):
    require(type(n) is int and n >= minimum, f"Invalid {label}")
    return n


def name(value):
    require(isinstance(value, str) and value.isprintable() and value.strip() == value and value,
            "Expected a nonempty printable name")
    return value


def unique_keys(items):
    result = {}
    for key, value in items:
        require(key not in result, f"Duplicate field: {key}")
        result[key] = value
    return result


def fields(obj, keys):
    require(type(obj) is dict and set(obj) == set(keys.split()), f"Expected fields: {keys}")


def check(plan):
    fields(plan, "cluster drain quorum online_votes qdevice nodes inventory moves")
    cluster, source = name(plan["cluster"]), name(plan["drain"])
    require(plan["qdevice"] is False, "QDevice or uncertain vote source requires manual review")
    for key in ("nodes", "inventory", "moves"):
        require(isinstance(plan[key], list), f"Expected list: {key}")
    nodes, available, issues = {}, {}, []
    for node in plan["nodes"]:
        fields(node, "name votes online free_mib reserve_mib")
        host = name(node["name"])
        require(host.casefold() not in {n.casefold() for n in nodes}, "Duplicate node")
        require(node["online"] is True, "Degraded or unknown membership requires manual review")
        require(number(node["votes"], "votes") == 1, "Only one vote per node is modeled")
        nodes[host] = node
        available[host] = number(node["free_mib"], "free_mib") - number(node["reserve_mib"], "reserve_mib")
    require(source in nodes and len(nodes) > 1, "Missing source or standalone node")
    require(number(plan["online_votes"], "online_votes", 1) == len(nodes),
            "Membership and observed votes disagree")
    threshold = number(plan["quorum"], "quorum", 1)
    require(threshold == len(nodes) // 2 + 1, "Unexpected quorum threshold. Review actual vote policy")
    remaining = len(nodes) - 1
    if remaining < threshold:
        issues.append("Insufficient votes during outage")
    del available[source]
    inventory = {number(i, "guest ID", 1) for i in plan["inventory"]}
    require(len(inventory) == len(plan["inventory"]), "Duplicate inventory ID")
    moved = set()
    for move in plan["moves"]:
        fields(move, "id target eligible need_mib")
        guest, target = number(move["id"], "guest ID", 1), name(move["target"])
        require(guest in inventory and guest not in moved, "Unknown or duplicate guest assignment")
        moved.add(guest)
        eligible = move["eligible"]
        require(type(eligible) is list and all(name(h) in available for h in eligible),
                "Eligible list must contain only known alternative nodes")
        require(target in available, "Invalid destination")
        if target not in eligible:
            issues.append(f"{guest}: {target} is not an eligible destination")
        available[target] -= number(move["need_mib"], "need_mib", 1)
    require(moved == inventory, "Not every inventory guest has an assignment")
    for host, free in available.items():
        if free < 0:
            issues.append(f"{host}: short by {-free} MiB after reserve")
    return {
        "cluster": cluster, "drain": source, "guests": len(moved),
        "votes_after": remaining, "observed_threshold": threshold,
        "vote_margin": remaining - threshold, "remaining_mib_after_reserve": available,
        "blockers": issues, "result": "BLOCKED" if issues else "ARITHMETIC_ONLY",
        "warning": "Not authorization. Verify fresh ownership, HA, storage, CPU, network and recovery.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        result = check(data)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["blockers"]))


if __name__ == "__main__":
    raise SystemExit(main())
