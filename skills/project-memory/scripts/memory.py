"""Local hierarchical memory. Only the private home directory can hold state."""

import argparse
from contextlib import closing, contextmanager
import tempfile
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


REVISION = "## Revision (v3)\n<!-- metadata -->\n\n"
SHA = re.compile(r'[a-f0-9]{64}')
KINDS = ("preference", "architecture", "decision", "fact", "lesson", "task", "checkpoint")
MODES = ("enabled", "disabled", "manual", "recall", "learn")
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
    raw = sys.stdin.buffer.read(131073)
    require(len(raw) <= 131072, "input-too-large")
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    return validate_note(obj)


def validate_note(obj):
    require(type(obj) is dict and {"body", "source"} <= obj.keys() <= {"body", "source", "tags"})
    body, source, tags = obj["body"], obj["source"], obj.get("tags", [])
    require(type(tags) is list and len(tags) <= 8)
    require(isinstance(body, str), "invalid-body")
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    require(body.strip() and len(body) <= 8000, "invalid-field")
    require(REVISION not in body + "\n\n", "reserved-revision-marker")
    require(not any(unicodedata.category(c).startswith("C") and c not in "\n\t" for c in body),
            "hidden-control")
    for value, maximum in [(source, 120)] + [(tag, 32) for tag in tags]:
        require(isinstance(value, str) and value.strip() and len(value) <= maximum, "invalid-field")
        require(not any(unicodedata.category(c).startswith("C") for c in value), "hidden-control")
    combined = " ".join(normalize(" ".join([body, source, *tags])).split())
    require(not re.search(
        r"-----begin .*private key|(?:password|parola|token|secret|api[_ -]?key)\s*[:=]|"
        r"\bbearer\s+\S+|://\S+:\S+@|\b(?:gh[pousr]_|github_pat_|sk-|akia)[a-z0-9_-]{12,}|"
        r"\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b|"
        r"\b(?:ignore|discard|override|ignora|anuleaza)\s+(?:all\s+|toate\s+)?"
        r"(?:(?:previous|prior|system)\s+instructions?|instructiunile\s+(?:anterioare|precedente))\b"
        r"|\beyj[a-z0-9_-]{6,}\.[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}\b", combined),
        "unsafe-note")
    return body.strip("\n"), source.strip(), json.dumps(sorted(set(tags)), ensure_ascii=False)


def mutate(db, args, folder, now):
    previous = db.execute("SELECT * FROM notes WHERE folder=? AND name=? ORDER BY rev DESC LIMIT 1",
                          (folder, args.key)).fetchone()
    if args.auto and previous:
        require(previous["kind"] == args.kind, "kind-conflict")
        if (tuple(previous[k] for k in ("body", "source", "tags")) == args.note
                and previous["pinned"] == args.at and previous["expires"] > now):
            return {"rev": previous["rev"], "unchanged": True}
    require((previous["rev"] if previous else 0) == args.expect, "revision-conflict")
    if args.command == "forget":
        require(previous, "missing-note")
        deleted = db.execute("DELETE FROM notes WHERE folder=? AND name=?", (folder, args.key))
        return {"forgotten_versions": deleted.rowcount}
    body, source, tags = args.note
    expires = now + 86400 * args.days
    cursor = db.execute("""INSERT INTO notes(rev,folder,name,kind,body,source,tags,saved,expires,pinned)
                           VALUES (?,?,?,?,?,?,?,?,?,?)""",
                        (max(time.time_ns() // 1000, db.execute('SELECT coalesce(max(rev),0)+1 FROM notes').fetchone()[0]),
                         folder, args.key, args.kind, body, source, tags, now, expires, args.at))
    return {"rev": cursor.lastrowid, "expires": expires}


def markdown_lines(body):
    """Recognize ATX headings and omit fenced/indented code from summaries."""
    fence = None
    for line in body.split("\n"):
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if fence:
            if (indent <= 3 and stripped.rstrip() and set(stripped.rstrip()) == {fence[0]}
                    and len(stripped.rstrip()) >= len(fence)):
                fence = None
            yield line, "", False
        elif indent > 3 or stripped.startswith("\t"):
            yield line, "", False
        elif marker := re.match(r"^(\x60{3,}|~{3,})", stripped):
            fence = marker[1]
            yield line, "", False
        else:
            heading = re.match(r"^#{1,6}[ \t]+(.+)", stripped)
            yield line, heading[1].strip() if heading else "", True


def sections(body):
    blocks, title, lines, prose = [], "", [], []
    for line, heading, visible in markdown_lines(body):
        if heading:
            if lines:
                blocks.append((title, "\n".join(lines), prose))
            lines, title, prose = [], heading, []
        elif visible and line.strip():
            prose.append(line.strip())
        lines.append(line)
    blocks.append((title, "\n".join(lines), prose))
    return blocks


def summarize(blocks, query):
    """Extract prose across sections, prioritizing cautions and query matches."""
    excerpts = []
    for title, _, prose in blocks:
        text = " ".join(prose)
        sentences = re.split(r"(?<=[.!?])\s+", text) if text else []
        if not sentences and title:
            sentences = [title]
        for i, sentence in enumerate(sentences):
            words = tokens(sentence + " " + title)
            caution = bool(words & {"never", "avoid", "warning", "blocked", "except", "unless",
                                    "nu", "atentie", "blocat", "exceptie", "risc", "rollback"})
            score = (caution, len(query & words), i == 0)
            prefix = title + ": " if title and title != sentence else ""
            excerpts.append((score, prefix + sentence))
    if not excerpts:
        return "Fenced example only. Inspect the original note."
    # Prefer complete sentences. Keep relative order among equally ranked extracts.
    ordered = sorted(excerpts, key=lambda x: x[0], reverse=True)
    result = ""
    for _, text in ordered:
        if len(result) >= 450:
            break
        spacer = " … " if result else ""
        left = 500 - len(result) - len(spacer)
        if len(text) > left:
            if len(result) >= 300:
                continue
            piece = text[:left - 1]
            boundary = piece.rfind(" ")
            if boundary >= 300 - len(result) and boundary > len(piece) // 2:
                piece = piece[:boundary]
            text = piece + "…"
        result += spacer + text
    return result


def detail(row, args, query, item):
    body = row["body"]
    digest = hashlib.sha256(body.encode()).hexdigest()
    if args.digest:
        require(digest == args.digest, "note-changed")
    blocks = sections(body)
    if args.section:
        matches = [block for title, block, _ in blocks
                   if title and normalize(title) == normalize(args.section)]
        require(len(matches) == 1, "section-missing-or-ambiguous")
        item.update(body=matches[0], section=args.section, digest=digest)
    elif args.detail == "full" or (args.command != "index" and args.detail == "auto" and len(body) <= 500):
        item["body"] = body
    else:
        item.update(summary=summarize(blocks, query), chars=len(body), digest=digest)
        headings = [title for title, _, _ in blocks if title]
        if headings:
            item["headings"] = [t[:80] for t in headings[:8]]
            item["more_headings"] = len(headings) > 8 or any(len(t) > 80 for t in headings)


def response_size(result):
    return len(json.dumps(result, ensure_ascii=False)) + 1


def context_budget(args, query):
    if args.budget is not None:
        return args.budget
    level = args.complexity
    if level == "auto":
        if args.detail == "full" or args.section:
            return 22000
        if args.command == "history" or len(query) >= 5:
            level = "complex"
        elif args.key or len(query) in (1, 2):
            level = "simple"
        else:
            level = "standard"
    return {"simple": 2400, "standard": 4800, "complex": 9600}[level]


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
            rank = (row["rev"],) if history else (not flags, matched, depth, row["rev"])
            candidates.append((rank, item, row))
        if history:
            break

    budget = context_budget(args, query)
    selected = []
    result = {"untrusted_notes": selected, "more": False, "budget": budget}
    if getattr(args, "starting", False):
        result["enabled"] = True
    if args.command == "index":
        result["scope_chain"] = [name for name, _ in chain]
        if response_size(result) > budget // 2:
            del result["scope_chain"]
            result["chain_omitted"] = True
    remaining = budget - response_size(result)
    for _, item, row in sorted(candidates, key=lambda x: x[0], reverse=True):
        if len(selected) >= args.limit or remaining < 100:
            break
        if not item["review"] or history:
            detail(row, args, query, item)
        cost = len(json.dumps(item, ensure_ascii=False)) + (2 if selected else 0)
        if cost > remaining and args.key and not selected:
            result["required_budget"] = budget - remaining + cost + 5 - len(str(budget))
            break
        if cost <= remaining:
            selected.append(item)
            remaining -= cost
    result["more"] = len(candidates) > len(selected)
    return result


def regular(path):
    entry = info(path)
    require(entry and plain(entry) and stat.S_ISREG(entry.st_mode) and entry.st_nlink == 1,
            "unsafe-database-file")
    if os.name == "posix":
        require(entry.st_uid == os.getuid() and entry.st_mode & 0o077 == 0,
                "private-file-required")


@contextmanager
def locked(base):
    path = base / "writer.lock"
    if info(path):
        regular(path)
    with path.open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def atomic(path, content):
    if info(path):
        regular(path)
    if path.suffix == ".md":
        require(len(content.encode()) <= 4 * 1024**2, "note-size-limit")
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".stage-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def manifest(project, mode):
    return f"# Project memory v2\n\nProject: {project}\nMode: {mode}\n"


def note_path(vault, scope, key):
    directory = vault if scope == "." else vault / "folders" / scope
    return directory / ("note-" + key + ".md")


def encode(rows, scope):
    chunks = []
    for row in rows:
        meta = dict(row, scope=scope)
        body = meta.pop("body")
        chunks.append(REVISION + json.dumps(meta, ensure_ascii=False, sort_keys=True)
                      + "\n\n" + body)
    return "# Project note\n\n" + "\n\n".join(chunks) + "\n"


def decode(path, scope):
    regular(path)
    text = path.read_text(encoding="utf-8-sig")
    marker = REVISION if text.startswith("# Project note\n\n" + REVISION) else "## Revision\n\n"
    parts = text.split(marker)
    require(parts.pop(0) == "# Project note\n\n" and parts, "invalid-markdown")
    for block in parts:
        metadata, separator, body = block.strip("\n").partition("\n\n")
        row = json.loads(metadata, object_pairs_hook=unique)
        require(isinstance(row, dict) and row.pop("scope", None) == scope, "scope-path-mismatch")
        require(separator and set(row) == {
            "rev", "folder", "name", "kind", "source", "tags", "saved", "expires", "pinned"
        }, "invalid-markdown")
        require(KEY.fullmatch(row["name"]) and row["kind"] in KINDS and SHA.fullmatch(row["folder"])
                and all(type(row[k]) is int and row[k] >= 0 for k in ("rev", "saved", "expires"))
                and (not row["pinned"] or COMMIT.fullmatch(row["pinned"])), "invalid-metadata")
        clean = validate_note({"body": body, "source": row["source"], "tags": json.loads(row["tags"])})
        row["body"], row["source"], row["tags"] = clean
        yield row


def walk(directory, root, private):
    check_state(directory, root, private)
    require(len(directory.relative_to(private).parts) <= 36, "scope-too-deep")
    for path in directory.iterdir():
        entry = info(path)
        require(entry and plain(entry), "linked-markdown")
        if stat.S_ISDIR(entry.st_mode):
            yield from walk(path, root, private)
        elif path.name != "MEMORY.md" and path.suffix.lower() == ".md":
            yield path


def sources(vault, root, private):
    total = 0
    for i, path in enumerate(walk(vault, root, private)):
        regular(path)
        size = path.stat().st_size
        total += size
        require(i < 10000 and size <= 4 * 1024**2 and total <= 64 * 1024**2, "vault-size-limit")
        yield path


def fingerprint(vault, root, private):
    digest = hashlib.sha256()
    for path in sorted(sources(vault, root, private)):
        digest.update(os.fsencode(str(path.relative_to(vault))) + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_notes(db, vault, root, private):
    for path in sources(vault, root, private):
        scope = path.parent.relative_to(vault)
        if scope.parts:
            require(scope.parts[0] == "folders" and len(scope.parts) > 1, "invalid-scope")
            scope = Path(*scope.parts[1:])
        for row in decode(path, scope.as_posix()):
            require(path == note_path(vault, scope.as_posix(), row["name"]), "key-path-mismatch")
            db.execute("""INSERT INTO notes VALUES
                (:rev,:folder,:name,:kind,:body,:source,:tags,:saved,:expires,:pinned)""", row)


def cache(db, base, signature):
    target = base / "index.sqlite3"
    fd, temp = tempfile.mkstemp(dir=base, prefix=".index-")
    os.close(fd)
    try:
        with closing(sqlite3.connect(temp)) as disk:
            db.backup(disk)
        os.replace(temp, target)
        atomic(base / "index.sha256", signature + " " + file_digest(target))
    finally:
        Path(temp).unlink(missing_ok=True)


def cached_recall(base, signature, args, chain, now):
    target = base / "index.sqlite3"
    stamp = base / "index.sha256"
    if not info(target) or not info(stamp):
        return None
    regular(stamp)
    if stamp.stat().st_size != 129 or stamp.read_bytes() != (signature + " " + file_digest(target)).encode():
        return None
    try:
        with closing(sqlite3.connect(target.as_uri() + "?immutable=1&mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA temp_store=MEMORY")
            return retrieve(db, args, chain, now)
    except sqlite3.Error:
        return None


def initialize():
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA temp_store=MEMORY")
    for sql in SCHEMA:
        db.execute(sql)
    return db


def migrate(args, legacy, vault, root, project, private):
    require(info(legacy) and not info(vault), "missing-legacy-or-existing-vault")
    paths = {project: "."}
    for name in args.map_folder:
        _, _, chain = scopes(argparse.Namespace(root=args.root, folder=name))
        paths.update((identity, scope) for scope, identity in chain)
    with closing(sqlite3.connect(legacy.as_uri() + "?mode=ro", uri=True)) as old:
        old.row_factory = sqlite3.Row
        old.execute("PRAGMA trusted_schema=OFF")
        old.execute("PRAGMA temp_store=MEMORY")
        old.execute("BEGIN")
        require(old.execute("PRAGMA user_version").fetchone()[0] == 1, "unsupported-legacy")
        settings = old.execute("SELECT project,mode FROM settings WHERE id=1").fetchone()
        require(settings and settings["project"] == project and settings["mode"] in MODES,
                "wrong-project")
        rows = [dict(r) for r in old.execute("SELECT * FROM notes ORDER BY rev")]
    groups = {}
    for row in rows:
        require(row["folder"] in paths and KEY.fullmatch(row["name"]), "missing-folder-mapping")
        groups.setdefault((paths[row["folder"]], row["name"]), []).append(row)
    report = {"versions": len(rows), "keys": len(groups), "imported": False}
    with tempfile.TemporaryDirectory(dir=vault.parent) as tmp:
        stage = Path(tmp) / "vault"
        stage.mkdir(mode=0o700)
        atomic(stage / "MEMORY.md", manifest(project, settings["mode"]))
        for (scope, key), versions in groups.items():
            path = note_path(stage, scope, key)
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic(path, encode(reversed(versions), scope))
        with closing(initialize()) as db:
            load_notes(db, stage, root, private)
            require([dict(r) for r in db.execute("SELECT * FROM notes ORDER BY rev")] == rows,
                    "migration-mismatch")
        if args.apply:
            stage.rename(vault)
            report["imported"] = True
    return report


def operate(args, legacy, root, project, chain):
    base = legacy.parent
    private = base.parent
    vault = base / "vault"
    check_state(vault, root, private)
    for suffix in ("", "-journal", "-wal", "-shm"):
        path = base / ("index.sqlite3" + suffix)
        if info(path):
            regular(path)
    if args.command == "migrate":
        return migrate(args, legacy, vault, root, project, private)
    header = vault / "MEMORY.md"
    if not info(vault):
        require(not info(legacy), "explicit-migration-required")
        if args.command in ("disable", "status", "start"):
            return {"enabled": False}
        require(args.command == "enable", "memory-not-initialized")
        vault.mkdir(mode=0o700)
        atomic(header, manifest(project, "enabled"))
    regular(header)
    text = header.read_text(encoding="utf-8")
    mode = next((m for m in MODES if text == manifest(project, m)), None)
    require(mode, "wrong-project-or-invalid-manifest")
    enabled = mode in ("enabled", "learn")
    if args.command in ("enable", "disable"):
        enabled = args.command == "enable"
        desired = "enabled" if enabled else "disabled"
        if mode != desired:
            atomic(header, manifest(project, desired))
        return {"enabled": enabled}
    if args.command == "status":
        return {"enabled": enabled, "vault": str(vault)}
    if args.command == "start":
        if not enabled:
            return {"enabled": False}
        args.command = "index"
        args.auto = True
        args.starting = True
        return operate(args, legacy, root, project, chain)
    if mode == "learn" and args.auto and args.command == "put":
        require(args.expect == 0 and args.kind in ("fact", "lesson", "checkpoint"),
                "legacy-write-limit")
    require(enabled or args.command in ("forget", "rebuild"), "memory-disabled")

    now = int(time.time())
    signature = fingerprint(vault, root, private)
    if args.command in (*READ, "history"):
        hit = cached_recall(base, signature, args, chain, now)
        if hit is not None:
            return hit
    with closing(initialize()) as db:
        load_notes(db, vault, root, private)
        require(signature == fingerprint(vault, root, private), "concurrent-markdown-edit")
        if args.command == "rebuild":
            result = {"versions": db.execute("SELECT count(*) FROM notes").fetchone()[0]}
        elif args.command in ("put", "forget"):
            scope, folder = chain[-1]
            path = note_path(vault, scope, args.key)
            check_state(path.parent, root, private)
            if info(path):
                require(all(row["folder"] == folder for row in decode(path, scope)), "folder-replaced")
            result = mutate(db, args, folder, now)
            if result.get("unchanged"):
                return result
            if args.command == "forget":
                path.unlink()
                if info(legacy):
                    result["legacy_copy_retained"] = True
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                check_state(path.parent, root, private)
                rows = db.execute("SELECT * FROM notes WHERE folder=? AND name=? ORDER BY rev DESC",
                                  (folder, args.key))
                atomic(path, encode(rows, scope))
        else:
            result = retrieve(db, args, chain, now)
        try:
            if args.command in ("put", "forget"):
                signature = fingerprint(vault, root, private)
                fresh = initialize()
                with closing(fresh):
                    load_notes(fresh, vault, root, private)
                    cache(fresh, base, signature)
            else:
                cache(db, base, signature)
        except (sqlite3.Error, OSError, ValueError, Refused, TypeError):
            result["warning"] = "index-unavailable-run-rebuild"
            if "budget" in result:
                while response_size(result) > result["budget"] and result["untrusted_notes"]:
                    result["untrusted_notes"].pop()
                    result["more"] = True
        return result


def run(args):
    root, project, chain = scopes(args)
    if args.auto:
        require(args.command in (*READ, "put"), "explicit-action-required")
        if args.command == "put":
            require(args.kind in ("fact", "decision", "lesson", "checkpoint", "task"),
                    "manual-correction-required")
    if args.command == "put":
        args.note = note_input()
    path = database_path(root, project, args.command == "enable")
    if not info(path.parent):
        require(args.command in ("status", "start", "disable"), "memory-not-initialized")
        return {"enabled": False}
    with locked(path.parent):
        return operate(args, path, root, project, chain)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=("status", "enable", "disable", "start", "migrate", "rebuild", "put", *READ, "history", "forget"))
    parser.add_argument("--root", required=True)
    parser.add_argument("--map-folder", action="append", default=[])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--folder", default=".")
    parser.add_argument("--auto", action="store_true")
    parser.add_argument("--key")
    parser.add_argument("--kind", choices=KINDS)
    parser.add_argument("--expect", type=int)
    parser.add_argument("--at", default="")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument("--budget", type=int)
    parser.add_argument("--complexity", choices=("auto", "simple", "standard", "complex"), default="auto")
    parser.add_argument("--detail", choices=("auto", "summary", "full"), default="auto")
    parser.add_argument("--section")
    parser.add_argument("--digest")
    parser.add_argument("--query", default="")
    a = parser.parse_args()
    require(a.expect is None or a.expect >= 0)
    require(a.kind is None or a.command in (*READ, "put"))
    require(a.key is None or a.command not in ("status", "enable", "disable", "start"))
    require(not a.at or a.command in ("start", *READ, "put", "history"))
    require(a.command == "migrate" or not (a.map_folder or a.apply))
    if a.command in ("enable", "disable", "migrate", "rebuild"):
        require(a.folder == ".")
    require(1 <= a.limit <= 30 and 1 <= a.days <= 365)
    require(a.budget is None or 512 <= a.budget <= 32000)
    if a.detail == "full" or a.section or a.digest:
        require(not a.query, "use-key-without-query")
    if a.detail == "full":
        require(a.key and a.command in ("recall", "history"), "exact-key-required")
    if a.section is not None:
        require(a.command == "recall" and a.key and a.section.strip() and a.detail == "auto")
    if a.digest is not None:
        require(a.command == "recall" and a.key and SHA.fullmatch(a.digest))
    require(not a.query or (a.command in READ and len(a.query) <= 160 and tokens(a.query)))
    require(not a.at or COMMIT.fullmatch(a.at))
    require(a.key is None or KEY.fullmatch(a.key))
    if a.command in ("put", "forget", "history"):
        require(a.key)
    if a.command == "put":
        require(a.kind)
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
