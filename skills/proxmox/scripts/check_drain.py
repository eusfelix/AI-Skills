"""Check one proposed node evacuation offline. Never contacts a cluster."""

import argparse
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(n, label, minimum=0):
    require(type(n) is int and minimum <= n <= 10**12, f"Invalid {label}")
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


def suggest(plan, limit=50000):
    """Find one feasible RAM placement, allowing replacement of every target."""
    baseline = check(plan)
    guests = plan["moves"]
    hosts = {n["name"]: n["free_mib"] - n["reserve_mib"]
             for n in plan["nodes"] if n["name"] != plan["drain"]}
    require(len(guests) <= 128 and len(hosts) <= 64, "Search supports 128 guests and 64 targets")
    for guest in guests:
        require(len(set(guest["eligible"])) == len(guest["eligible"]), "Duplicate eligible node")
    reasons = []
    if baseline["vote_margin"] < 0:
        reasons.append("Insufficient votes during outage")
    if min(hosts.values()) < 0:
        reasons.append("A destination is already below reserve")
    if sum(g["need_mib"] for g in guests) > sum(hosts.values()):
        reasons.append("Total RAM demand exceeds available RAM")
    for g in guests:
        if not any(hosts[h] >= g["need_mib"] for h in g["eligible"]):
            reasons.append(f"Guest {g['id']} cannot fit any eligible node")
    order = sorted(guests, key=lambda g: (len(g["eligible"]), -g["need_mib"], g["id"]))
    selected, failed = {}, set()
    steps = 0

    def search(i):
        nonlocal steps
        if steps >= limit:
            raise TimeoutError
        steps += 1
        if i == len(order):
            return True
        state = (i, tuple(hosts.values()))
        if state in failed:
            return False
        guest = order[i]
        need = guest["need_mib"]
        for host in sorted(guest["eligible"], key=lambda h: (hosts[h], h)):
            if hosts[host] < need:
                continue
            hosts[host] -= need
            selected[guest["id"]] = host
            if search(i + 1):
                return True
            hosts[host] += need
        failed.add(state)
        return False

    try:
        found = not reasons and search(0)
    except TimeoutError:
        return {"result": "UNKNOWN", "blockers": ["Search limit reached"], "steps": steps}
    if not found:
        return {"result": "BLOCKED", "steps": steps,
                "blockers": reasons or ["No joint placement satisfies RAM and eligibility"]}
    proposal = [dict(g, target=selected[g["id"]]) for g in guests]
    report = check(dict(plan, moves=proposal))
    require(not report["blockers"], "Candidate failed independent arithmetic check")
    return dict(report, proposed_moves=proposal, steps=steps, original_blockers=baseline["blockers"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--suggest", action="store_true", help="Replace targets in a validated input plan")
    args = parser.parse_args()
    try:
        with args.plan.open("rb") as stream:
            raw = stream.read(262145)
        require(len(raw) <= 262144, "Input exceeds 256 KiB")
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
        result = suggest(data) if args.suggest else check(data)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["blockers"]))


if __name__ == "__main__":
    raise SystemExit(main())
