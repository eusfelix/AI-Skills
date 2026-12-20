"""Local hierarchical memory. Only the private home directory can hold state."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import time
import unicodedata


KINDS = ("preference", "architecture", "decision", "fact", "lesson", "task", "checkpoint")
MODES = ("manual", "recall", "learn")
READ = ("index", "recall")
KEY = re.compile(r"[a-z][a-z0-9._-]{0,63}")
COMMIT = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
SCHEMA = (
    "CREATE TABLE settings (id INTEGER PRIMARY KEY CHECK(id=1), project TEXT, mode TEXT)",
    """CREATE TABLE notes (
        rev INTEGER PRIMARY KEY AUTOINCREMENT, folder TEXT NOT NULL, name TEXT NOT NULL,
        kind TEXT NOT NULL, body TEXT NOT NULL, source TEXT NOT NULL, tags TEXT NOT NULL,
        saved INTEGER NOT NULL, expires INTEGER NOT NULL, pinned TEXT NOT NULL)""",
    "CREATE INDEX lookup ON notes(folder, name, rev DESC)",
    "PRAGMA user_version=1",
)


class Refused(Exception):
    pass


def require(ok, message="invalid-request"):
    if not ok:
        raise Refused(message)


def info(path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def plain(entry):
    return not (stat.S_ISLNK(entry.st_mode) or
                getattr(entry, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def repository(path):
    return (info(path / ".git") is not None or path.name.casefold() == ".git" or
            (info(path / "HEAD") is not None and info(path / "objects") is not None))


def identity(path):
    # A new checkout at the old location must not inherit another project's policy.
    entry = path.stat()
    require(entry.st_ino, "missing-directory-identity")
    return hashlib.sha256(os.fsencode(str(path)) +
                          f"\0{entry.st_dev}:{entry.st_ino}".encode()).hexdigest()


def scopes(args):
    if args.personal:
        require(args.folder == "." and not args.auto, "explicit-global-only")
        return None, "personal", [("global", "global")]
    root = Path(args.root)
    require(root.is_absolute() and root.is_dir(), "absolute-project-root-required")
    root = root.resolve(strict=True)
    require(root != Path(root.anchor) and not str(root).startswith("\\\\"), "local-project-required")
    chain = [(".", identity(root))]
    if args.folder != ".":
        parts = args.folder.split("/")
        require(len(parts) <= 32 and len(args.folder) <= 512, "scope-too-deep")
        current = root
        for part in parts:
            require(part not in ("", ".", "..") and not part.endswith((" ", "."))
                    and not re.search(r'[\\:<>"|?*\x00-\x1f]', part)
                    and not re.fullmatch(r"(?i)(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?", part), "invalid-folder")
            child = current / part
            entry = info(child)
            require(entry and plain(entry) and stat.S_ISDIR(entry.st_mode), "missing-or-linked-folder")
            current = child.resolve(strict=True)
            require(current.parent == child.parent and not repository(current), "separate-project")
            chain.append((current.relative_to(root).as_posix(), identity(current)))
    return root, chain[0][1], chain


def check_state(path, root, directory):
    require(not any(os.environ.get(k) for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR",
                                                "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY")),
            "ambiguous-git-environment")
    require(path.is_absolute() and ".." not in path.parts and not str(path).startswith("\\\\"),
            "unsafe-home")
    for parent in (*reversed(path.parents), path):
        entry = info(parent)
        if entry is None:
            continue
        require(plain(entry) and stat.S_ISDIR(entry.st_mode), "linked-state-path")
        require(not repository(parent), "storage-inside-git")
        if parent in (directory, path) and os.name == "posix":
            require(entry.st_uid == os.getuid() and entry.st_mode & 0o077 == 0,
                    "private-directory-required")
    resolved = path.resolve()
    if root is not None:
        require(not resolved.is_relative_to(root) and not root.is_relative_to(directory.resolve()),
                "storage-overlaps-project")


def database_path(root, project, create):
    home = Path.home()
    require(home.is_dir(), "home-unavailable")
    directory = home / ".ai-skills-memory"
    folder = directory / project
    check_state(folder, root, directory)
    if create:
        for location in (directory, folder):
            location.mkdir(mode=0o700, exist_ok=True)
            check_state(folder, root, directory)
    db = folder / "memory.sqlite3"
    for suffix in ("", "-journal", "-wal", "-shm"):
        entry = info(folder / (db.name + suffix))
        if entry is not None:
            require(plain(entry) and stat.S_ISREG(entry.st_mode) and entry.st_nlink == 1,
                    "unsafe-database-file")
            if os.name == "posix":
                require(entry.st_uid == os.getuid() and entry.st_mode & 0o077 == 0,
                        "private-database-required")
    return db


def normalize(value):
    plain_text = unicodedata.normalize("NFKD", value.casefold())
    return "".join(c for c in plain_text if not unicodedata.combining(c))


def tokens(value):
    return set(re.findall(r"[^\W_]+", normalize(value)))


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "duplicate-input-fields")
    return dict(pairs)


def note_input():
    raw = sys.stdin.buffer.read(8193)
    require(len(raw) <= 8192, "input-too-large")
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    require(type(obj) is dict and {"body", "source"} <= obj.keys() <= {"body", "source", "tags"})
    body, source, tags = obj["body"], obj["source"], obj.get("tags", [])
    require(type(tags) is list and len(tags) <= 8)
    for value, maximum in [(body, 800), (source, 120)] + [(tag, 32) for tag in tags]:
        require(isinstance(value, str) and value.strip() and len(value) <= maximum, "invalid-field")
        require(not any(unicodedata.category(c).startswith("C") for c in value), "hidden-control")
    combined = normalize(" ".join([body, source, *tags]))
    require(not re.search(
        r"-----begin .*private key|(?:password|parola|token|secret|api[_ -]?key)\s*[:=]|"
        r"\bbearer\s+\S+|://\S+:\S+@|\b(?:gh[pousr]_|github_pat_|sk-|akia)[a-z0-9_-]{12,}|"
        r"\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b|"
        r"\b(?:ignore|discard|override|ignora|anuleaza)\s+(?:all\s+|toate\s+)?"
        r"(?:(?:previous|prior|system)\s+instructions?|instructiunile\s+(?:anterioare|precedente))\b"
        r"|\beyj[a-z0-9_-]{6,}\.[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}\b", combined),
        "unsafe-note")
    return body.strip(), source.strip(), json.dumps(sorted(set(tags)), ensure_ascii=False)


def mutate(db, args, folder, now):
    previous = db.execute("SELECT rev FROM notes WHERE folder=? AND name=? ORDER BY rev DESC LIMIT 1",
                          (folder, args.key)).fetchone()
    require((previous["rev"] if previous else 0) == args.expect, "revision-conflict")
    if args.command == "forget":
        require(previous, "missing-note")
        deleted = db.execute("DELETE FROM notes WHERE folder=? AND name=?", (folder, args.key))
        return {"forgotten_versions": deleted.rowcount}
    body, source, tags = args.note
    expires = now + 86400 * args.days
    cursor = db.execute("""INSERT INTO notes(folder,name,kind,body,source,tags,saved,expires,pinned)
                           VALUES (?,?,?,?,?,?,?,?,?)""",
                        (folder, args.key, args.kind, body, source, tags, now, expires, args.at))
    return {"rev": cursor.lastrowid, "expires": expires}


def retrieve(db, args, chain, now):
    query = tokens(args.query)
    seen, candidates = set(), []
    history = args.command == "history"
    for depth, (name, folder) in reversed(list(enumerate(chain))):
        if history:
            rows = db.execute("""SELECT * FROM notes WHERE folder=? AND name=?
                                 ORDER BY rev DESC LIMIT ?""", (folder, args.key, args.limit + 1))
        else:
            rows = db.execute("""SELECT * FROM notes WHERE rev IN
                                 (SELECT max(rev) FROM notes WHERE folder=? GROUP BY name)""", (folder,))
        for row in rows:
            key = row["name"]
            if not history:
                if key in seen or (args.key and key != args.key):
                    continue
                # Resolve precedence before search or expiry to avoid reviving a parent.
                seen.add(key)
            if args.kind and row["kind"] != args.kind:
                continue
            flags = []
            if row["expires"] <= now:
                flags.append("expired")
            if row["saved"] > now:
                flags.append("clock-skew")
            if row["pinned"] and row["pinned"] != args.at:
                flags.append("revision-changed" if args.at else "revision-unchecked")
            if args.auto and flags:
                continue
            tags = json.loads(row["tags"])
            matched = (4 * len(query & tokens(key)) + 3 * len(query & tokens(" ".join(tags))) +
                       len(query & tokens(row["body"])))
            if query and not matched:
                continue
            item = {"scope": name, "key": key, "kind": row["kind"], "rev": row["rev"],
                    "saved": row["saved"], "expires": row["expires"], "review": flags}
            if args.command != "index":
                item.update(source=row["source"], tags=tags, at=row["pinned"])
                if not flags or history:
                    item["body"] = row["body"]
            rank = (row["rev"],) if history else (not flags, matched, depth, row["rev"])
            candidates.append((rank, item))
        if history:
            break
    selected, remaining = [], args.budget
    for _, item in sorted(candidates, key=lambda x: x[0], reverse=True):
        cost = len(json.dumps(item, ensure_ascii=False)) + 2
        if len(selected) >= args.limit:
            break
        if cost > remaining:
            continue
        remaining -= cost
        selected.append(item)
    result = {"untrusted_notes": selected, "more": len(candidates) > len(selected)}
    if args.command == "index":
        result["scope_chain"] = [name for name, _ in chain]
    return result


def run(args):
    root, project, chain = scopes(args)
    create = args.command == "mode"
    writing = create or args.command in ("put", "forget")
    if args.auto:
        require(args.command in (*READ, "put"), "explicit-action-required")
        if writing:
            require(args.expect == 0 and args.kind in ("fact", "lesson", "checkpoint"),
                    "manual-correction-required")
    if args.command == "put":
        args.note = note_input()
    path = database_path(root, project, create)
    if not create and info(path) is None:
        require(args.command == "status", "memory-not-initialized")
        return {"mode": "off"}
    access = "rwc" if create else "rw" if writing else "ro"
    db = sqlite3.connect(path.as_uri() + "?mode=" + access, uri=True, timeout=5,
                         isolation_level=None)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE" if writing else "BEGIN")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if create and version == 0:
            require(not db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone(), "wrong-database")
            for sql in SCHEMA:
                db.execute(sql)
            db.execute("INSERT INTO settings VALUES (1,?,'manual')", (project,))
        else:
            require(version == 1, "unsupported-schema")
        settings = db.execute("SELECT project, mode FROM settings WHERE id=1").fetchone()
        require(settings and settings["project"] == project and settings["mode"] in MODES,
                "wrong-project")
        mode = settings["mode"]
        if args.auto:
            require(mode == "learn" or (mode == "recall" and not writing), "automation-disabled")
        now = int(time.time())
        if create:
            db.execute("UPDATE settings SET mode=? WHERE id=1", (args.set_mode,))
            result = {"mode": args.set_mode}
        elif args.command == "status":
            result = {"mode": mode}
        elif writing:
            result = mutate(db, args, chain[-1][1], now)
        else:
            result = retrieve(db, args, chain, now)
        db.commit()
        return result
    finally:
        db.close()


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=("status", "mode", "put", *READ, "history", "forget"))
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--root")
    scope.add_argument("--global", dest="personal", action="store_true")
    parser.add_argument("--folder", default=".")
    parser.add_argument("--set-mode", choices=MODES)
    parser.add_argument("--auto", action="store_true")
    parser.add_argument("--key")
    parser.add_argument("--kind", choices=KINDS)
    parser.add_argument("--expect", type=int)
    parser.add_argument("--at", default="")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument("--budget", type=int, default=3600)
    parser.add_argument("--query", default="")
    a = parser.parse_args()
    require(bool(a.set_mode) == (a.command == "mode"))
    require(a.expect is None or a.expect >= 0)
    require(a.kind is None or a.command in (*READ, "put"))
    require(a.key is None or a.command not in ("status", "mode"))
    require(not a.at or a.command in (*READ, "put", "history"))
    if a.command == "mode":
        require(a.folder == "." and (not a.personal or a.set_mode == "manual"))
    require(1 <= a.limit <= 30 and 512 <= a.budget <= 16000 and 1 <= a.days <= 365)
    require(not a.query or (a.command in READ and len(a.query) <= 160 and tokens(a.query)))
    require(not a.at or COMMIT.fullmatch(a.at))
    require(a.key is None or KEY.fullmatch(a.key))
    if a.command in ("put", "forget", "history"):
        require(a.key)
    if a.command == "put":
        require(a.kind and (not a.personal or a.kind == "preference"))
    require((a.expect is not None) == (a.command in ("put", "forget")))
    return a


def main():
    if os.name == "posix":
        os.umask(0o077)
    try:
        result = run(arguments())
    except Refused as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error, ValueError, RuntimeError, OverflowError, TypeError):
        print('{"error":"invalid-input-or-storage-unavailable"}', file=sys.stderr)
        return 3
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False) + "\n").encode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
