"""Local secret vault. Saves a connection once, then hands it to child processes by name.

No command prints a secret field or opens a window. Only add waits for a person, who
runs it in their own terminal. The file is not named secrets.py because that would shadow
the standard library module of the same name.
"""

import argparse
import base64
import getpass
import json
import locale
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import quote


NAME = re.compile(r"[A-Z][A-Z0-9_]{1,63}")
# Names that change how a child process starts would turn a secret into code.
RESERVED = re.compile(r"(?:LD_|DYLD_|PYTHON|BASH_).*|PATH|PATHEXT|HOME|USERPROFILE|ENV|IFS|SHELL|"
                      r"COMSPEC|SYSTEMROOT|WINDIR|TEMP|TMP|TMPDIR|NODE_OPTIONS|PERL5OPT|RUBYOPT")
FIELD = re.compile(r"[a-z][a-z0-9_]{0,31}")
# Fields an agent may see. Any other field, including an unknown one, is secret.
VISIBLE = frozenset(("url", "host", "port", "user", "database", "path", "key_file", "email",
                     "domain", "region", "bucket", "account", "client_id", "tenant", "topic"))
# Presets use the same notation as --fields: name, name=default or name:optional.
TYPES = {
    "token": "value",
    "login": "user+password",
    "home-assistant": "url+token",
    "api": "url+token",
    "server": "host+port+user+password",
    "ssh": "host+port=22+user+password",
    "ssh-key": "host+port=22+user+key_file+passphrase:optional",
    "database": "host+port+database+user+password",
    "mail": "host+port=587+user+password",
}
MIN_LENGTH, MAX_LENGTH, MAX_FIELDS = 4, 4096, 16
MAX_SCAN, MAX_LOG = 5 * 1024**2, 1024**2
WARN_DAYS = 30
SYSTEMD = "/usr/bin/systemd-creds"
WINDOWS = os.name == "nt"
RUN_FAILED = 125  # The wrapper failed. Every other code belongs to the child.


# Text for the person running add. Replies for agents stay in JSON with fixed codes.
TEXT = {
    "en": {
        "name": "Name (for example HOMEASSISTANT): ",
        "type": "What are you saving?",
        "choice": "Number: ",
        "hidden": "hidden",
        "optional": "optional, Enter skips it",
        "keep": "Enter keeps the current one",
        "replace": "{} already exists. Change it? [y/N]: ",
        "saved": "Saved {}. You can return to the agent.",
        "retry": "Not accepted. ",
        "paste": "If pasting fails, use right-click.",
        "invalid-name": "Use letters, digits and underscores, starting with a letter.",
        "invalid-choice": "Choose a number from the list.",
        "invalid-value": f"Use one line with {MIN_LENGTH} to {MAX_LENGTH} characters.",
        "missing-value": "This field is required.",
        "invalid-url": "Use an address such as http://192.0.2.10:8123, without a password or a ? part.",
        "invalid-host": "Use only a host name or IP address.",
        "invalid-port": "Use a number from 1 to 65535.",
        "kept-existing": "Nothing changed.",
        "too-many-attempts": "Too many attempts. Nothing changed.",
        "interactive-terminal-required": "Run this command in your own terminal.",
        "failed": "Could not save it ({}). Tell the agent this code.",
        "labels": {"value": "Token or password", "url": "Address (URL)", "host": "Host or IP", "port": "Port",
                   "user": "User name", "password": "Password", "token": "Token", "database": "Database",
                   "key_file": "Path to the private key", "passphrase": "Key passphrase"},
    },
    "ro": {
        "name": "Nume (de exemplu HOMEASSISTANT): ",
        "type": "Ce vrei să salvezi?",
        "choice": "Numărul: ",
        "hidden": "nu se vede când scrii",
        "optional": "opțional, Enter sare peste",
        "keep": "Enter păstrează valoarea actuală",
        "replace": "{} există deja. Îl modific? [d/N]: ",
        "saved": "Am salvat {}. Te poți întoarce la agent.",
        "retry": "Nu e bun. ",
        "paste": "Dacă nu se lipește, folosește click dreapta.",
        "invalid-name": "Folosește litere, cifre și _, cu o literă la început.",
        "invalid-choice": "Alege un număr din listă.",
        "invalid-value": f"Pune un singur rând, între {MIN_LENGTH} și {MAX_LENGTH} caractere.",
        "missing-value": "Câmpul ăsta e obligatoriu.",
        "invalid-url": "Pune o adresă ca http://192.0.2.10:8123, fără parolă și fără partea cu ?.",
        "invalid-host": "Pune doar numele sau IP-ul.",
        "invalid-port": "Pune un număr între 1 și 65535.",
        "kept-existing": "Nu am schimbat nimic.",
        "too-many-attempts": "Prea multe încercări. Nu am schimbat nimic.",
        "interactive-terminal-required": "Rulează comanda în terminalul tău.",
        "failed": "Nu am putut salva ({}). Spune-i agentului acest cod.",
        "labels": {"value": "Token sau parolă", "url": "Adresa (URL)", "host": "Host sau IP", "port": "Port",
                   "user": "Utilizator", "password": "Parolă", "token": "Token", "database": "Baza de date",
                   "key_file": "Calea către cheia privată", "passphrase": "Parola cheii"},
    },
}


class Refused(Exception):
    pass


class Missing(Refused):
    """A secret the user still has to add."""

    def __init__(self, name):
        super().__init__(f"not-found:{name}")
        self.name = name


def require(ok, message):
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


def store(create=False):
    home = Path.home().resolve()
    require(home.is_dir() and not str(home).startswith("\\\\"), "local-home-required")
    folder = home / ".ai-skills-secrets"
    for parent in (folder, *folder.parents):
        require(info(parent / ".git") is None, "storage-inside-git")
    if create:
        folder.mkdir(mode=0o700, exist_ok=True)
    entry = info(folder)
    if entry is not None:
        require(plain(entry) and stat.S_ISDIR(entry.st_mode), "unsafe-storage-directory")
        if not WINDOWS:
            require(entry.st_uid == os.getuid() and not entry.st_mode & 0o077,
                    "private-directory-required")
    if create:
        (folder / "inbox").mkdir(mode=0o700, exist_ok=True)
    return folder


def canonical(name):
    """Accept homeassistant or my-router and use one spelling everywhere."""
    name = name.strip().upper().replace("-", "_").replace(" ", "_")
    require(NAME.fullmatch(name) and not RESERVED.fullmatch(name), "invalid-name")
    return name


def location(name, create=False, kind="secret"):
    require(name == canonical(name), "invalid-name")
    # The prefix also keeps names such as CON away from Windows device files.
    return store(create) / f"{kind}-{name}.json"


def dpapi(data, name, protect):
    """Encrypt for the current Windows account. The name is bound to the blob."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]

    def blob(raw):
        buffer = ctypes.create_string_buffer(raw, len(raw))
        return Blob(len(raw), ctypes.cast(buffer, ctypes.c_void_p)), buffer

    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes, free.restype = [ctypes.c_void_p], ctypes.c_void_p
    call = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    pointer = ctypes.POINTER(Blob)
    call.argtypes = [pointer, ctypes.c_void_p, pointer, ctypes.c_void_p, ctypes.c_void_p,
                     wintypes.DWORD, pointer]
    call.restype = wintypes.BOOL
    source, _keep = blob(data)
    entropy, _keep_entropy = blob(b"ai-skills-secrets:" + name.encode())
    result = Blob()
    ui_forbidden = 1
    require(call(ctypes.byref(source), None, ctypes.byref(entropy), None, None,
                 ui_forbidden, ctypes.byref(result)),
            "cannot-encrypt" if protect else "cannot-decrypt-for-this-account")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        ctypes.memset(result.data, 0, result.size)
        free(result.data)


def systemd(action, data, name):
    """Encrypt with the root-only host key of systemd 250+. No terminal, no prompt."""
    try:
        done = subprocess.run([SYSTEMD, "--with-key=host", f"--name=ai-skills-{name}", action, "-", "-"],
                              input=data, capture_output=True, timeout=20, start_new_session=True)
    except (OSError, subprocess.TimeoutExpired):
        raise Refused("systemd-creds-unavailable") from None
    require(done.returncode == 0 and done.stdout, "cannot-decrypt-on-this-host")
    return done.stdout


def protect(name, raw):
    if WINDOWS:
        return "dpapi", dpapi(raw, name, True)
    if sys.platform == "linux" and os.getuid() == 0 and os.path.exists(SYSTEMD):
        try:
            data = systemd("encrypt", raw, name)
            if systemd("decrypt", data, name) == raw:
                return "systemd", data
        except Refused:
            pass
    return "file", raw


def unprotect(name, scheme, data):
    if scheme == "dpapi" and WINDOWS:
        return dpapi(data, name, False)
    if scheme == "systemd" and sys.platform == "linux":
        return systemd("decrypt", data, name)
    require(scheme == "file" and not WINDOWS, f"saved-on-another-system:{name}")
    return data


def replace_file(path, data):
    # mkstemp creates an owner-only file. Replace the target in one step.
    handle, temporary = tempfile.mkstemp(prefix=".new-", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def token_expiry(value):
    """Read the unverified expiry of a JWT such as a Home Assistant token, as a reminder only."""
    parts = value.split(".")
    if len(parts) != 3:
        return None
    try:
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
        expiry = claims.get("exp")
        return int(expiry) if type(expiry) in (int, float) and 0 < expiry < 253402300800 else None
    except (ValueError, AttributeError, RecursionError):
        return None


def save(name, fields):
    """Encrypt the secret fields together. Keep the others readable for the agent."""
    require(fields and len(fields) <= MAX_FIELDS, "invalid-fields")
    path = location(name, create=True)
    secret = {field: value for field, value in fields.items() if field not in VISIBLE}
    scheme, data = protect(name, json.dumps(secret).encode("ascii"))
    expiries = [expiry for expiry in map(token_expiry, secret.values()) if expiry]
    record = {"version": 1, "name": name, "scheme": scheme, "saved": int(time.time()),
              "expires": min(expiries, default=None), "order": list(fields),
              "visible": {field: value for field, value in fields.items() if field in VISIBLE},
              "data": base64.b64encode(data).decode("ascii")}
    replace_file(path, json.dumps(record).encode("ascii"))
    require(load(name)[0] == fields, "verification-failed")
    location(name, kind="pending").unlink(missing_ok=True)
    note("save", [name])


def load(name):
    path = location(name)
    entry = info(path)
    if entry is None:
        raise Missing(name)
    require(plain(entry) and stat.S_ISREG(entry.st_mode) and entry.st_nlink == 1
            and entry.st_size <= 1024**2, f"unsafe-secret-file:{name}")
    if not WINDOWS:
        require(entry.st_uid == os.getuid() and not entry.st_mode & 0o077,
                f"private-file-required:{name}")
    try:
        record = json.loads(path.read_text(encoding="ascii"))
        require(record["version"] == 1 and record["name"] == name, f"damaged:{name}")
        require(type(record["saved"]) is int and type(record["expires"]) in (int, type(None)),
                f"damaged:{name}")
        data = unprotect(name, record["scheme"], base64.b64decode(record["data"], validate=True))
        secret, visible = json.loads(data), record["visible"]
        # A visible field cannot replace a secret one, or the other way round.
        require(visible.keys() <= VISIBLE and not secret.keys() & VISIBLE
                and sorted(record["order"]) == sorted([*secret, *visible]), f"damaged:{name}")
        fields = {field: {**secret, **visible}[field] for field in record["order"]}
        require(all(FIELD.fullmatch(f) and type(v) is str for f, v in fields.items()), f"damaged:{name}")
        return fields, record
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Refused(f"damaged:{name}") from None


def secrets_in(name, fields):
    """Map a label to each text that must be masked in output or found by scan."""
    masks = {name if field == "value" else f"{name}.{field}": value
             for field, value in fields.items() if field not in VISIBLE}
    if "user" in fields and "password" in fields:
        masks[f"{name}.login"] = f"{fields['user']}:{fields['password']}"
    return masks


def select(item):
    """Resolve NAME[.FIELD][:VARIABLE] to variables for a child process."""
    source, _, target = item.partition(":")
    name, _, field = source.partition(".")
    name = canonical(name)
    fields, record = load(name)
    prefix = target or name
    if field:
        require(field in fields, f"unknown-field:{name}")
        variables = {target or f"{name}_{field.upper()}": fields[field]}
    else:
        variables = {prefix if f == "value" else f"{prefix}_{f.upper()}": v for f, v in fields.items()}
    require(all(NAME.fullmatch(v) and not RESERVED.fullmatch(v) for v in variables), "invalid-variable")
    return name, variables, secrets_in(name, fields), record


def add_command(name):
    """Build the line a user can paste into their own terminal."""
    stable = store() / "vault.py"
    script = stable if info(stable) else Path(__file__).resolve()
    if WINDOWS:
        def show(text):
            return f'"{text}"' if re.search(r"[^\w\\:.~-]", text) else text
        # A quoted program needs different syntax in cmd and PowerShell, so prefer the launcher.
        python = "py -3" if shutil.which("py") else "python" if shutil.which("python") else show(sys.executable)
        return f"{python} {show(str(script))} add {name}"
    if script == stable:
        return f"python3 ~/.ai-skills-secrets/vault.py add {name}"
    return f"python3 {shlex.quote(str(script))} add {name}"


def note(action, names, **details):
    """Append names and outcomes, never values or arguments. Logging cannot block a job."""
    try:
        path = store() / "log.jsonl"
        entry = info(path)
        if entry is not None and entry.st_size > MAX_LOG:
            os.replace(path, path.with_name("log.old.jsonl"))
        row = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "action": action, "names": names, **details}
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
        handle = os.open(path, flags, 0o600)
        try:
            os.write(handle, (json.dumps(row) + "\n").encode("ascii"))
        finally:
            os.close(handle)
    except (OSError, Refused):
        pass


def check(field, value):
    """Return a cleaned value or explain why this field cannot hold it."""
    value = value.strip()
    require(value, "missing-value")
    if field not in VISIBLE:
        require(value.isprintable() and MIN_LENGTH <= len(value) <= MAX_LENGTH, "invalid-value")
        return value
    require(value.isprintable() and len(value) <= 1024, "invalid-value")
    if field == "url":
        # User info and query strings often carry credentials, and this field is visible.
        require(re.fullmatch(r"[a-z][a-z0-9+.-]*://[^\s/?#@]+(/[^\s?#]*)?", value, re.I), "invalid-url")
    elif field == "host":
        require(re.fullmatch(r"[^\s/@?#]+", value), "invalid-host")
    elif field == "port":
        require(re.fullmatch(r"[0-9]{1,5}", value) and 1 <= int(value) <= 65535, "invalid-port")
    return value


def parse_plan(text):
    """Read host+port=22+passphrase:optional. Plus signs need no quoting in any shell."""
    plan = []
    for part in text.split("+"):
        match = re.fullmatch(r"([a-z][a-z0-9_]{0,31})(?:=([^+]*)|(:optional))?", part)
        require(match, "invalid-fields")
        field, default, optional = match.groups()
        require(default is None or field in VISIBLE, "secret-value-in-command")
        plan.append({"field": field, "default": default, "optional": bool(optional)})
    names = [step["field"] for step in plan]
    require(len(set(names)) == len(names) <= MAX_FIELDS and ("value" not in names or len(names) == 1),
            "invalid-fields")
    return plan


def find_plan(name):
    """Use what the agent prepared, otherwise the fields of the existing entry."""
    path = location(name, kind="pending")
    if info(path) is not None:
        try:
            plan = json.loads(read_text(path))
            return [{"field": s["field"], "default": s["default"], "optional": s["optional"]} for s in plan]
        except (ValueError, KeyError, TypeError):
            raise Refused(f"damaged-plan:{name}") from None
    if info(location(name)) is not None:
        return [{"field": field, "default": None, "optional": False} for field in load(name)[0]]
    return None


def visible_settings(items):
    settings = {}
    for item in items:
        field, separator, value = item.partition("=")
        require(separator and FIELD.fullmatch(field), "use --set field=value")
        require(field in VISIBLE, "secret-value-in-command")
        settings[field] = check(field, value)
    return settings


def prepare(args):
    """Describe the needed fields so that the user is asked only for what is missing."""
    name, settings = canonical(args.name), visible_settings(args.set)
    if args.type or args.fields:
        plan = parse_plan(args.fields or TYPES[args.type])
    else:
        plan = find_plan(name) or parse_plan(TYPES["token"])
    require(settings.keys() <= {step["field"] for step in plan}, "unknown-field")
    for step in plan:
        step["default"] = settings.get(step["field"], step["default"])
    replace_file(location(name, create=True, kind="pending"), json.dumps(plan).encode("ascii"))
    return {"prepared": name, "fields": [step["field"] for step in plan],
            "hidden": [step["field"] for step in plan if step["field"] not in VISIBLE],
            "user_add_command": add_command(name), "inbox_file": str(store() / "inbox" / f"{name}.txt")}


def update(args):
    """Change visible fields without asking for the secret again."""
    name = canonical(args.name)
    fields, settings = load(name)[0], visible_settings(args.set)
    require(settings and settings.keys() <= fields.keys(), f"unknown-field:{name}")
    save(name, {**fields, **settings})
    return {"updated": describe(name)}


def language():
    """Use the language saved by start, otherwise the system's."""
    try:
        chosen = (store() / "language").read_text(encoding="ascii").strip()
    except (OSError, ValueError, Refused):
        chosen = ""
    if chosen not in TEXT:
        system = locale.getlocale()[0] or os.environ.get("LANG", "")
        chosen = "ro" if system.lower().startswith("ro") else "en"
    return chosen


def ask(text, prompt, clean, hidden=False):
    for _ in range(3):
        try:
            return clean(getpass.getpass(prompt) if hidden else input(prompt))
        except Refused as error:
            hint = " " + text["paste"] if hidden and WINDOWS else ""
            print("  " + text["retry"] + text.get(str(error), str(error)) + hint)
    raise Refused("too-many-attempts")


def ask_field(text, step, current):
    field, known = step["field"], step["default"] or current
    hidden = field not in VISIBLE
    hints = []
    if hidden:
        hints.append(text["hidden"])
    if hidden and known:
        hints.append(text["keep"])
    elif step["optional"] and not known:
        hints.append(text["optional"])
    prompt = text["labels"].get(field, field)
    prompt += f" ({', '.join(hints)})" if hints else ""
    prompt += f" [{known}]" if known and not hidden else ""

    def clean(value):
        if not value.strip() and (known or step["optional"]):
            return known
        return check(field, value)

    return ask(text, prompt + ": ", clean, hidden)


def add(args):
    """Guide a person in their own terminal. The agent never sees this input."""
    # Refuse pipes so that automation fails at once and nothing passes through an agent.
    require(sys.stdin.isatty() and sys.stdout.isatty(), "interactive-terminal-required")
    text = TEXT[language()]
    name = canonical(args.name) if args.name else ask(text, text["name"], canonical)
    current = {}
    if info(location(name)) is not None:
        answer = input(text["replace"].format(name)).strip().lower()
        require(answer in ("y", "yes", "d", "da"), "kept-existing")
        try:
            current = load(name)[0]
        except Refused:
            pass  # An unreadable entry can still be replaced in full.
    plan = parse_plan(TYPES[args.type]) if args.type else find_plan(name) if current else None
    if plan is None and info(location(name, kind="pending")) is not None:
        plan = find_plan(name)
    if plan is None and not args.name:
        kinds = list(TYPES)
        print(text["type"])
        for number, kind in enumerate(kinds, 1):
            print(f"  {number}. {kind} ({', '.join(s['field'] for s in parse_plan(TYPES[kind]))})")

        def choose(answer):
            require(answer.strip() in {str(n) for n in range(1, len(kinds) + 1)}, "invalid-choice")
            return kinds[int(answer) - 1]

        plan = parse_plan(TYPES[ask(text, text["choice"], choose)])
    fields = {}
    for step in plan or parse_plan(TYPES["token"]):
        value = ask_field(text, step, current.get(step["field"]))
        if value:
            fields[step["field"]] = value
    save(name, fields)
    print(text["saved"].format(name))


def read_text(path, limit=1024**2):
    entry = info(path)
    require(entry is not None, "file-not-found")
    require(plain(entry) and stat.S_ISREG(entry.st_mode) and entry.st_size <= limit, "unsuitable-file")
    try:
        return path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Refused("file-is-not-utf8") from None


def check_new(name, replace):
    require(info(location(name)) is None or replace, f"already-exists:{name} use --replace")


def describe(name, record=None):
    record = record or load(name)[1]
    row = {"name": name, "usable": True, "visible": record["visible"],
           "hidden": [field for field in record["order"] if field not in VISIBLE],
           "protection": record["scheme"], "saved": time.strftime("%Y-%m-%d", time.localtime(record["saved"]))}
    if record["expires"]:
        days = int((record["expires"] - time.time()) // 86400)
        row.update(expires=time.strftime("%Y-%m-%d", time.gmtime(record["expires"])), days_left=days)
        if days <= WARN_DAYS:
            row["warning"] = "expired" if days < 0 else "expires-soon"
    return row


def start(args):
    """Prepare everything. Safe to repeat."""
    folder = store(create=True)
    probe = "VAULT_CHECK"
    raw = os.urandom(24)
    scheme, data = protect(probe, raw)
    require(unprotect(probe, scheme, data) == raw, "protection-check-failed")
    if args.lang:
        replace_file(folder / "language", args.lang.encode("ascii"))
    # Clients keep skills in versioned caches. Scheduled jobs need a path that stays.
    stable, source = folder / "vault.py", Path(__file__).resolve()
    if source != stable and (info(stable) is None or stable.read_bytes() != source.read_bytes()):
        replace_file(stable, source.read_bytes())
    windowless = Path(sys.executable).with_name("pythonw.exe")
    scheduler = windowless if WINDOWS and windowless.exists() else sys.executable
    return {"ready": True, "scheduler_python": str(scheduler), "language": language(),
            "vault": str(stable), "inbox": str(folder / "inbox"), "python": sys.executable,
            "protection": scheme, "encrypted": scheme != "file",
            "user_add_command": add_command("NAME"), **list_secrets(None)}


def save_secret(args):
    name = canonical(args.name)
    check_new(name, args.replace)
    inbox = store(create=True) / "inbox" / f"{name}.txt"
    if args.stdin:
        raw = sys.stdin.buffer.read(65537)
        require(len(raw) <= 65536, "input-too-large")
        try:
            content = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise Refused("input-is-not-utf8") from None
    else:
        content = read_text(inbox, 65536)
    plan = find_plan(name) or parse_plan(TYPES["token"])
    if [step["field"] for step in plan] == ["value"]:
        fields = {"value": check("value", content)}
    else:
        given = {}
        for line in filter(str.strip, content.splitlines()):
            field, separator, value = line.partition("=")
            require(separator, "use-one-field=value-per-line")
            given[field.strip()] = value
        require(given.keys() <= {step["field"] for step in plan}, "unknown-field")
        fields = {}
        for step in plan:
            value = given.get(step["field"], "").strip() or step["default"]
            require(value or step["optional"], f"missing-field:{step['field']}")
            if value:
                fields[step["field"]] = check(step["field"], value)
    save(name, fields)
    if not args.stdin:
        inbox.unlink()
    return {"saved": describe(name)}


def import_file(args):
    """Copy chosen entries from a dotenv file without showing them. The source stays unchanged."""
    entries = {}
    for line in read_text(Path(args.file)).splitlines():
        match = re.fullmatch(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_.]*)\s*=\s*(.*?)\s*", line)
        if match:
            key, value = match.groups()
            quoted = re.fullmatch(r"""(["'])(.*?)\1(?:\s+#.*)?""", value)
            entries[key] = quoted[2] if quoted else re.split(r"\s+#", value)[0]
    if not args.names:
        return {"available": sorted(entries), "next": "repeat with the names to import"}
    chosen = {}
    for item in args.names:
        key, _, target = item.partition(":")
        name, _, field = (target or key).partition(".")
        name, field = canonical(name), field or "value"
        require(key in entries, "key-not-in-file")
        require(FIELD.fullmatch(field) and field not in chosen.get(name, {}), "invalid-fields")
        check_new(name, args.replace)
        chosen.setdefault(name, {})[field] = check(field, entries[key])
    require(all("value" not in f or len(f) == 1 for f in chosen.values()), "invalid-fields")
    for name, fields in chosen.items():
        save(name, fields)
    return {"imported": [describe(name) for name in chosen], "source": "unchanged"}


def list_secrets(_args):
    folder = store()
    rows = []
    for path in sorted(folder.glob("secret-*.json")) if info(folder) else []:
        name = path.name[len("secret-"):-len(".json")]
        try:
            rows.append(describe(name))
        except (Refused, OSError) as error:
            rows.append({"name": name, "usable": False,
                         "error": str(error) if isinstance(error, Refused) else "storage-failure"})
    result = {"secrets": rows}
    waiting = {"waiting_for_user": folder.glob("pending-*.json"),
               "unsaved_inbox_files": (folder / "inbox").glob("*.txt")}
    for label, paths in waiting.items():
        names = sorted(path.stem.replace("pending-", "", 1) for path in paths)
        if names:
            result[label] = names
    return result


def remove(args):
    name = canonical(args.name)
    paths = [location(name, kind=kind) for kind in ("secret", "pending")]
    require(any(info(path) is not None for path in paths), f"not-found:{name}")
    for path in paths:
        path.unlink(missing_ok=True)
    note("remove", [name])
    return {"removed": name}


def scan(args):
    """Look for stored values in files, for example before a commit. Git history is not read."""
    root = Path(args.root).resolve()
    require(root.is_dir(), "folder-not-found")
    folder = store()
    require(folder != root and folder not in root.parents, "choose-a-project-folder")
    values, skipped = {}, []
    for path in folder.glob("secret-*.json"):
        name = path.name[len("secret-"):-len(".json")]
        try:
            values.update(secrets_in(name, load(name)[0]))
        except Refused:
            skipped.append(name)
    finder = Redactor(values) if values else None
    found, checked, unread = [], 0, 0
    for parent, folders, files in os.walk(root):
        folders[:] = [f for f in folders if f != ".git" and Path(parent, f) != folder]
        for filename in files:
            path = Path(parent, filename)
            try:
                entry = path.lstat()
                if not stat.S_ISREG(entry.st_mode) or entry.st_size > MAX_SCAN:
                    unread += 1
                    continue
                content = path.read_bytes()
            except OSError:
                unread += 1
                continue
            checked += 1
            names = {finder.patterns[m].decode()[1:-1] for m in finder.regex.findall(content)} if finder else ()
            found += [{"file": path.relative_to(root).as_posix(), "name": name} for name in sorted(names)]
    return {"clean": not (found or skipped), "found": found[:100], "found_count": len(found),
            "files_checked": checked, "files_skipped": unread, "secrets_skipped": skipped}


def show_log(args):
    path = store() / "log.jsonl"
    rows = read_text(path, 2 * MAX_LOG).splitlines() if info(path) else []
    return {"entries": [json.loads(row) for row in rows[-max(1, min(args.limit, 200)):]]}


class Redactor:
    """Mask known values in a byte stream, including values split between reads."""

    def __init__(self, values):
        self.patterns = {}
        for name, value in values.items():
            raw = value.encode("utf-8")
            forms = {raw, base64.b64encode(raw), base64.urlsafe_b64encode(raw),
                     base64.b64encode(raw).rstrip(b"="), base64.urlsafe_b64encode(raw).rstrip(b"="),
                     quote(value, safe="").encode(), quote(value).encode(),
                     json.dumps(value)[1:-1].encode(), repr(value)[1:-1].encode("utf-8"),
                     json.dumps(value, ensure_ascii=False)[1:-1].encode("utf-8")}
            for form in forms:
                self.patterns[form] = f"[{name}]".encode()
        ordered = sorted(self.patterns, key=len, reverse=True)
        self.regex = re.compile(b"|".join(re.escape(p) for p in ordered))
        self.buffer = b""

    def feed(self, data, final=False):
        self.buffer += data
        keep = len(self.buffer)
        if not final:
            # Hold back only a tail that could still grow into a known value.
            for pattern in self.patterns:
                for size in range(min(len(pattern) - 1, len(self.buffer)), 0, -1):
                    if self.buffer.endswith(pattern[:size]):
                        keep = min(keep, len(self.buffer) - size)
                        break
        output, position = [], 0
        for match in self.regex.finditer(self.buffer):
            if match.start() >= keep:
                break
            output += [self.buffer[position:match.start()], self.patterns[match.group()]]
            position = match.end()
        end = max(keep, position)
        output.append(self.buffer[position:end])
        self.buffer = self.buffer[end:]
        return b"".join(output)


def relay(source, target, redactor):
    writable = target is not None  # pythonw.exe has no output streams.
    while True:
        chunk = source.read1(65536)
        text = redactor.feed(chunk, final=not chunk)
        if text and writable:
            try:
                target.write(text)
                target.flush()
            except (OSError, ValueError):
                writable = False  # Keep draining so the child is not blocked.
        if not chunk:
            return


def report(message, output=None):
    line = json.dumps(message)
    if output:
        output.write(line.encode("ascii") + b"\n")
        output.flush()
    else:
        print(line, file=sys.stderr, flush=True)


def run(items, command, output=None):
    require(items and command, "usage: run NAME[.FIELD][:VARIABLE] ... -- program [arguments]")
    names, variables, masks = [], {}, {}
    for item in items:
        name, exposed, hidden, record = select(item)
        require(not variables.keys() & exposed.keys(), "duplicate-variable")
        names.append(name)
        variables.update(exposed)
        masks.update(hidden)
        warning = describe(name, record).get("warning")
        if warning:
            report({"warning": f"{warning}:{name}"}, output)
    program = shutil.which(command[0])
    require(program, "program-not-found")
    child = subprocess.Popen([program, *command[1:]], env={**os.environ, **variables},
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             # A windowless scheduled job must not open a console for its program.
                             creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS and sys.stdout is None else 0)
    targets = [output or getattr(stream, "buffer", None) for stream in (sys.stdout, sys.stderr)]
    details = {"program": os.path.basename(program), "pid": child.pid}
    note("run", names, **details)
    threads = [threading.Thread(target=relay, args=(source, target, Redactor(masks)))
               for source, target in zip((child.stdout, child.stderr), targets)]
    for thread in threads:
        thread.start()
    while True:
        try:
            code = child.wait()
            break
        except KeyboardInterrupt:
            pass  # The child received the same interrupt and decides how to stop.
    for thread in threads:
        thread.join()
    code = code if code >= 0 else 128 - code
    note("exit", names, code=code, **details)
    return code


def main(argv):
    if argv[:1] == ["run"]:
        items, output = [], None
        try:
            usage = "usage: run [--output FILE] NAME[.FIELD][:VARIABLE] ... -- program [arguments]"
            require("--" in argv, usage)
            split = argv.index("--")
            items, command = argv[1:split], argv[split + 1:]
            if items[:1] == ["--output"]:
                require(len(items) > 2, usage)
                output = open(items[1], "ab")
                items = items[2:]
            return run(items, command, output)
        except (Refused, OSError) as error:
            reply = {"error": str(error) if isinstance(error, Refused) else "cannot-start-or-read"}
            note("refused", [i for i in items if re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", i)], **reply)
            if isinstance(error, Missing):
                reply["user_add_command"] = add_command(error.name)
            report(reply, output)
            return RUN_FAILED
        finally:
            if output:
                output.close()

    parser = argparse.ArgumentParser(
        description=__doc__, epilog="run [--output FILE] NAME[.FIELD][:VARIABLE] ... -- program [arguments]  "
        "starts a program with the named secrets in its environment")
    commands = parser.add_subparsers(dest="command", required=True)
    entry = commands.add_parser("start", help="prepare the vault and show what is available")
    entry.add_argument("--lang", choices=sorted(TEXT), help="language the user sees in add")
    entry = commands.add_parser("save", help="store inbox/NAME.txt and delete that file")
    entry.add_argument("name")
    entry.add_argument("--replace", action="store_true")
    entry.add_argument("--stdin", action="store_true", help="read from private standard input instead")
    entry = commands.add_parser("add", help="fill in an entry, with hidden secrets, in your own terminal")
    entry.add_argument("name", nargs="?")
    entry.add_argument("--type", choices=TYPES)
    entry = commands.add_parser("prepare", help="choose which fields the user will be asked for")
    entry.add_argument("name")
    source = entry.add_mutually_exclusive_group()
    source.add_argument("--type", choices=TYPES)
    source.add_argument("--fields", help="for example host+port=22+user+password")
    entry.add_argument("--set", action="append", default=[], metavar="FIELD=VALUE", help="a visible field")
    entry = commands.add_parser("update", help="change visible fields such as the host")
    entry.add_argument("name")
    entry.add_argument("--set", action="append", default=[], metavar="FIELD=VALUE", required=True)
    entry = commands.add_parser("import", help="copy entries from a dotenv file")
    entry.add_argument("--file", required=True)
    entry.add_argument("--replace", action="store_true")
    entry.add_argument("names", nargs="*", metavar="KEY[:NAME[.FIELD]]")
    commands.add_parser("list", help="show names, never values")
    commands.add_parser("remove", help="delete one secret").add_argument("name")
    commands.add_parser("scan", help="find stored values in project files").add_argument("--root", required=True)
    commands.add_parser("log", help="show recent use").add_argument("--limit", type=int, default=20)
    args = parser.parse_args(argv)
    action = {"start": start, "add": add, "prepare": prepare, "update": update, "save": save_secret,
              "import": import_file, "list": list_secrets, "remove": remove,
              "scan": scan, "log": show_log}[args.command]
    code = 0
    if args.command == "add":
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(errors="replace")
    try:
        result = action(args)
        if result is not None:
            print(json.dumps(result))
        code = int(args.command == "scan" and not result["clean"])
    except Refused as error:
        reason = str(error)
        text = TEXT[language()] if args.command == "add" else {}
        if text:
            print(text.get(reason) or text["failed"].format(reason), file=sys.stderr)
        else:
            print(json.dumps({"error": reason}), file=sys.stderr)
        code = 2
    except (OSError, EOFError, KeyboardInterrupt):
        print(json.dumps({"error": "storage-or-input-failure"}), file=sys.stderr)
        code = 3
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
