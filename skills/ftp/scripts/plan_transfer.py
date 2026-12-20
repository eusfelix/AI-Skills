"""Review supplied evidence offline. No network access or system operations."""

import argparse
import json
from pathlib import Path
import re
import unicodedata


def require(ok, message="Invalid plan"):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "Duplicate JSON field")
    return dict(pairs)


def components(path):
    require(isinstance(path, str) and path.isprintable() and len(path) <= 1024, "Invalid path")
    parts = path.split("/")
    require(len(parts) <= 64)
    for part in parts:
        require(part and not part.endswith((".", " ")) and not re.search(r'[\\:*?"<>|]', part),
                "Use portable relative filenames")
        require(not re.fullmatch(r"(?i)(con|conin\$|conout\$|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]) *(\..*)?", part),
                "Reserved name")
    return parts


def inventory(rows, names, files, directories):
    require(type(rows) is list)
    index = {}
    for row in rows:
        require(type(row) is dict and set(row) == {"path", "bytes", "sha256"})
        parts = components(row["path"])
        prefix = ""
        for part in parts:
            prefix += "/" + part
            folded = unicodedata.normalize("NFC", prefix.casefold())
            require(names.setdefault(folded, prefix) == prefix, "Case or Unicode collision")
        path = row["path"]
        require(path not in index, "Duplicate path")
        directories.update("/".join(parts[:i]) for i in range(1, len(parts)))
        files.add(path)
        require(type(row["bytes"]) is int and 0 <= row["bytes"] < 2**63, "Invalid byte count")
        digest = row["sha256"]
        require(digest is None or (type(digest) is str and re.fullmatch("[0-9a-f]{64}", digest)),
                "Expected lowercase SHA-256 or null")
        index[path] = (row["bytes"], digest)
    return index


def evaluate(plan):
    require(type(plan) is dict and set(plan) == {"direction", "complete", "local", "remote"})
    require(plan["direction"] in ("upload", "download"))
    require(plan["complete"] is True, "Confirm both inventories are complete and stable")
    names, files, directories = {}, set(), set()
    local, remote = [inventory(plan[k], names, files, directories) for k in ("local", "remote")]
    require(files.isdisjoint(directories), "File and directory conflict")
    source, dest = (local, remote) if plan["direction"] == "upload" else (remote, local)
    require(source, "Empty source requires manual review")
    groups = {k: [] for k in ("stage_new", "skip_verified", "keep_destination", "blockers")}
    total = 0
    for path in sorted(files):
        if path not in source:
            groups["keep_destination"].append(path)
        elif path not in dest:
            groups["stage_new"].append(path)
            total += source[path][0]
        elif source[path] == dest[path] and source[path][1]:
            groups["skip_verified"].append(path)
        else:
            size, digest = source[path]
            old_size, old_digest = dest[path]
            if size != old_size:
                reason = "size_conflict"
            elif not digest or not old_digest:
                reason = "digest_missing"
            else:
                reason = "content_conflict"
            groups["blockers"].append({"path": path, "reason": reason})
    return dict(groups, direction=plan["direction"], new_bytes=total,
                warning="Plan only. No overwrite, resume or deletion. Recheck paths and verify staged bytes.")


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
