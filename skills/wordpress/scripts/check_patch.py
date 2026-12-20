"""Review supplied evidence offline. No network access or system operations."""

import argparse
import json
from pathlib import Path
import re


def require(ok, message="Invalid plan"):
    if not ok:
        raise ValueError(message)


def label(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9._-]{1,60}", value), "Invalid ID")
    return value


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "Duplicate JSON field")
    return dict(pairs)


def version(value):
    # Only use this comparison for a vendor-confirmed monotone numeric release line.
    require(value is None or type(value) is str)
    if not value or not re.fullmatch(r"(?:0|[1-9][0-9]{0,7})(?:\.(?:0|[1-9][0-9]{0,7})){1,3}", value):
        return None
    parts = tuple(map(int, value.split(".")))
    return parts + (0,) * (4 - len(parts))


def evaluate(plan):
    require(type(plan) is dict and set(plan) == {"items", "restore_tested", "staging_passed", "incident"})
    for key in ("restore_tested", "staging_passed", "incident"):
        require(type(plan[key]) is bool, "Use explicit booleans")
    require(type(plan["items"]) is list and plan["items"])
    blockers, seen, rows, builds = [], set(), [], {}
    if plan["incident"]:
        blockers.append("Preserve evidence and coordinate containment before routine rollout")
    if not plan["restore_tested"]:
        blockers.append("Restore unverified")
    if not plan["staging_passed"]:
        blockers.append("Staging unverified")
    for item in plan["items"]:
        require(type(item) is dict and set(item) == {
            "component", "advisory", "fixed", "target", "running", "same_line", "retested"})
        component, advisory = label(item["component"]), label(item["advisory"])
        pair = (component.casefold(), advisory.casefold())
        require(pair not in seen, "Duplicate component/advisory")
        seen.add(pair)
        observed = (item["target"], item["running"])
        require(builds.setdefault(pair[0], observed) == observed, "Conflicting builds for one instance")
        require(type(item["same_line"]) is bool and type(item["retested"]) is bool)
        fixed, target, running = [version(item[k]) for k in ("fixed", "target", "running")]
        if not item["same_line"] or not fixed:
            result = "vendor_review"
        elif not target or target < fixed:
            result = "target_unproven"
        elif not running:
            result = "runtime_unknown"
        elif running != target:
            result = "runtime_differs"
        elif not item["retested"]:
            result = "retest_required"
        else:
            result = "supplied_evidence_matches"
        if result != "supplied_evidence_matches":
            blockers.append([component, advisory, result])
        rows.append({"component": component, "advisory": advisory, "result": result})
    return {"items": rows, "blockers": blockers,
            "scope": "Supplied patch evidence only. No discovery, vendor lookup or live verification."}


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
