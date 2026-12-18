"""Check a local task dependency list without executing any steps."""

import argparse
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def check(tasks):
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("expected a nonempty array of tasks")
    dependencies = {}
    states = {}
    for row in tasks:
        if not isinstance(row, dict) or set(row) - {"id", "needs", "state", "note"}:
            raise ValueError("task must contain only id, needs, state and optional note")
        name, needs, state = (row.get(key) for key in ("id", "needs", "state"))
        if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", name):
            raise ValueError("invalid or missing task ID")
        if name in dependencies:
            raise ValueError(f"duplicate task ID: {name}")
        if (not isinstance(needs, list) or not all(isinstance(d, str) for d in needs)
                or len(needs) != len(set(needs))):
            raise ValueError(f"{name}: needs must be an array of distinct IDs")
        if state not in ("pending", "done", "blocked", "unknown"):
            raise ValueError(f"{name}: missing or invalid state")
        note = row.get("note", "")
        if not isinstance(note, str) or (state != "pending" and not note.strip()):
            raise ValueError(f"{name}: provide a text note for evidence, blocker or uncertainty")
        states[name] = state
        dependencies[name] = needs
    for name, needs in dependencies.items():
        missing = sorted(set(needs) - dependencies.keys())
        if missing:
            raise ValueError(f"{name}: missing prerequisites {missing}")
    try:
        TopologicalSorter(dependencies).prepare()
    except CycleError as exc:
        raise ValueError("dependency cycle: " + " -> ".join(exc.args[1])) from None

    result = {"done": [], "blocked": [], "unknown": [], "ready": [], "waiting": {}}
    for name, needs in dependencies.items():
        unmet = [item for item in needs if states[item] != "done"]
        if states[name] == "done" and unmet:
            raise ValueError(f"{name}: marked done with unfinished prerequisites {unmet}")
        if states[name] != "pending":
            result[states[name]].append(name)
        elif unmet:
            result["waiting"][name] = unmet
        else:
            result["ready"].append(name)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        tasks = json.loads(args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
        print(json.dumps(check(tasks), indent=2))
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
