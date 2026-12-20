"""Export synthetic Romanian behavior prompts or the separate human scoring key."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evaluation/behavior.tsv"


def prepare(path=CASES):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != ["skill", "prompt", "required", "failure"]:
            raise ValueError("Unexpected behavior trial columns")
        rows = list(reader)
    prompts, keys = {}, {}
    for row in rows:
        if None in row or not all(value and value.strip() for value in row.values()):
            raise ValueError("Incomplete or extra behavior field")
        prompt = row["prompt"]
        # Stable opaque IDs keep the same prompt paired across catalog revisions.
        code = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]
        if code in prompts:
            raise ValueError("Duplicate prompt or trial ID")
        prompts[code] = {"id": code, "prompt": prompt}
        keys[code] = {"id": code, "skill": row["skill"],
                      "required": row["required"], "failure": row["failure"]}
    expected = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    actual = {row["skill"] for row in rows}
    if not expected or actual != expected:
        raise ValueError(f"Missing trials {sorted(expected - actual)}, unknown {sorted(actual - expected)}")
    return prompts, keys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", action="store_true", help="Export the reviewer key only")
    parser.add_argument("--output", type=Path, help="New UTF-8 JSONL file (default stdout)")
    args = parser.parse_args()
    try:
        prompts, keys = prepare()
        data = keys if args.key else prompts
        lines = "".join(json.dumps(data[k], ensure_ascii=False) + "\n" for k in sorted(data))
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as out:
                out.write(lines)
        else:
            sys.stdout.buffer.write(lines.encode("utf-8"))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
