"""Local secret vault. Saves a connection once, then hands it to child processes by name.

No command prints a readable secret field or opens a window. Only add waits for a person, who
runs it in their own terminal. The file is not named secrets.py because that would shadow
the standard library module of the same name.
"""

import argparse
import base64
import getpass
import hashlib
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
from urllib.parse import quote, urlsplit


NAME = re.compile(r"[A-Z][A-Z0-9_]{1,63}")
# Names that change how a child process starts would turn a secret into code.
RESERVED = re.compile(r"(?:LD_|DYLD_|PYTHON|BASH_).*|PATH|PATHEXT|HOME|USERPROFILE|ENV|IFS|SHELL|"
                      r"COMSPEC|SYSTEMROOT|WINDIR|TEMP|TMP|TMPDIR|NODE_OPTIONS|PERL5OPT|RUBYOPT")
FIELD = re.compile(r"[a-z][a-z0-9_]{0,31}")
PROJECT_ID = re.compile(r"[0-9a-f]{12}")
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
    "website": "url+user+password",
}
MIN_LENGTH, MAX_LENGTH, MAX_FIELDS = 4, 4096, 16
MAX_SCAN, MAX_LOG = 5 * 1024**2, 1024**2
WARN_DAYS = 30
SYSTEMD = "/usr/bin/systemd-creds"
WINDOWS = os.name == "nt"
RUN_FAILED = 125  # The wrapper failed. Every other code belongs to the child.
PLUGIN = "opencode_browser.js"
BROWSE_SECONDS = 60


# Text for the person running add. Replies for agents stay in JSON with fixed codes.
TEXT = {
    "en": {
        "name": "Name (for example HOMEASSISTANT): ",
        "type": "What are you saving?",
        "choice": "Number: ",
        "hidden": "hidden",
        "optional": "optional, Enter skips it",
        "keep": "Enter keeps the current one",
        "global": "{}: available in all your projects.",
        "project": "{}: only for the project {}.",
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
        "global": "{}: disponibil în toate proiectele tale.",
        "project": "{}: doar pentru proiectul {}.",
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


def project_id(path):
    """Identify a project by its resolved folder. An ID also accepts a folder that has moved."""
    if PROJECT_ID.fullmatch(path) and info(store() / "projects" / path / "project.json"):
        return path
    folder = Path(path).expanduser().resolve()
    require(folder.is_dir(), "project-folder-not-found")
    home = Path.home().resolve()
    require(folder != home and folder not in home.parents and not folder.is_relative_to(store()),
            "choose-a-project-folder")
    return identify(folder)


def identify(folder):
    return hashlib.sha256(os.path.normcase(str(folder)).encode("utf-8", "surrogatepass")).hexdigest()[:12]


def project_path(scope):
    try:
        path = json.loads(read_text(store() / "projects" / scope / "project.json"))["path"]
        require(type(path) is str, "damaged-project")
        return path
    except (ValueError, KeyError, TypeError):
        raise Refused("damaged-project") from None


def place(scope, create=None):
    """Return the folder of a scope. None means global, for every project of this account."""
    base = store(create is not None)
    if scope is None:
        return base
    folder = base / "projects" / scope
    if create:
        for path in (folder.parent, folder):
            path.mkdir(mode=0o700, exist_ok=True)
        if info(folder / "project.json") is None:
            replace_file(folder / "project.json", json.dumps({"path": create}).encode("ascii"))
    for path in (folder.parent, folder):
        entry = info(path)
        require(entry is None or plain(entry) and stat.S_ISDIR(entry.st_mode), "unsafe-storage-directory")
        require(WINDOWS or entry is None or entry.st_uid == os.getuid() and not entry.st_mode & 0o077,
                "private-directory-required")
    return folder


def location(name, scope=None, kind="secret"):
    require(name == canonical(name), "invalid-name")
    # The prefix also keeps names such as CON away from Windows device files.
    return place(scope) / f"{kind}-{name}.json"


def scopes(project=None):
    """List where to look, nearest first. A scheduled job names its project explicitly."""
    if project:
        return [project_id(project), None]
    try:
        current = Path.cwd().resolve()
    except OSError:
        return [None]
    known = (identify(folder) for folder in (current, *current.parents))
    return [scope for scope in known if info(place(scope) / "project.json")] + [None]


def all_scopes():
    folders = (store() / "projects").glob("*/project.json")
    return [None] + sorted(path.parent.name for path in folders if PROJECT_ID.fullmatch(path.parent.name))


def find(name, project=None, kinds=("secret",)):
    """Return the scope that holds a name. An entry of another project is never used silently."""
    for scope in scopes(project):
        if any(info(location(name, scope, kind)) is not None for kind in kinds):
            return scope
    for scope in all_scopes():
        if any(info(location(name, scope, kind)) is not None for kind in kinds):
            raise Refused(f"belongs-to-another-project:{name}")
    raise Missing(name)


def open_project(path):
    """Return the scope of a project folder and register it on first use."""
    scope = project_id(path)
    if scope != path:
        place(scope, create=str(Path(path).expanduser().resolve()))
    return scope


def target_scope(args, name):
    """Use the requested place, else that of the existing or prepared entry."""
    if args.project:
        return open_project(args.project)
    if args.everywhere:
        return None
    try:
        return find(name, None, ("pending", "secret"))
    except Missing:
        raise Refused("choose-global-or-project") from None


def scope_row(scope):
    if scope is None:
        return {"scope": "global"}
    return {"scope": "project", "project": project_path(scope), "project_id": scope}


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


def save(name, fields, scope=None):
    """Encrypt the secret fields together. Keep the others readable for the agent."""
    require(fields and len(fields) <= MAX_FIELDS, "invalid-fields")
    store(create=True)
    path = location(name, scope)
    secret = {field: value for field, value in fields.items() if field not in VISIBLE}
    scheme, data = protect(name, json.dumps(secret).encode("ascii"))
    expiries = [expiry for expiry in map(token_expiry, secret.values()) if expiry]
    record = {"version": 1, "name": name, "scheme": scheme, "saved": int(time.time()),
              "expires": min(expiries, default=None), "order": list(fields),
              "visible": {field: value for field, value in fields.items() if field in VISIBLE},
              "data": base64.b64encode(data).decode("ascii")}
    replace_file(path, json.dumps(record).encode("ascii"))
    require(load(name, scope)[0] == fields, "verification-failed")
    location(name, scope, "pending").unlink(missing_ok=True)
    note("save", [name], **log_scope(scope))


def load(name, scope=None):
    path = location(name, scope)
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


def select(item, project=None):
    """Resolve NAME[.FIELD][:VARIABLE] to variables for a child process."""
    source, _, target = item.partition(":")
    name, _, field = source.partition(".")
    name = canonical(name)
    scope = find(name, project)
    fields, record = load(name, scope)
    prefix = target or name
    if field:
        require(field in fields, f"unknown-field:{name}")
        variables = {target or f"{name}_{field.upper()}": fields[field]}
    else:
        variables = {prefix if f == "value" else f"{prefix}_{f.upper()}": v for f, v in fields.items()}
    require(all(NAME.fullmatch(v) and not RESERVED.fullmatch(v) for v in variables), "invalid-variable")
    return name, variables, secrets_in(name, fields), record, scope


def add_command(name, scope=None):
    """Build the line a user can paste into their own terminal, from any folder."""
    stable = store() / "vault.py"
    script = stable if info(stable) else Path(__file__).resolve()
    ending = f" add {name}" + (f" --project {scope}" if scope else "")
    if WINDOWS:
        def show(text):
            return f'"{text}"' if re.search(r"[^\w\\:.~-]", text) else text
        # A quoted program needs different syntax in cmd and PowerShell, so prefer the launcher.
        python = "py -3" if shutil.which("py") else "python" if shutil.which("python") else show(sys.executable)
        return f"{python} {show(str(script))}{ending}"
    if script == stable:
        return f"python3 ~/.ai-skills-secrets/vault.py{ending}"
    return f"python3 {shlex.quote(str(script))}{ending}"


def log_scope(scope):
    return {"project": scope} if scope else {}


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


def find_plan(name, scope):
    """Use what the agent prepared, otherwise the fields of the existing entry."""
    path = location(name, scope, "pending")
    if info(path) is not None:
        try:
            plan = json.loads(read_text(path))
            return [{"field": s["field"], "default": s["default"], "optional": s["optional"]} for s in plan]
        except (ValueError, KeyError, TypeError):
            raise Refused(f"damaged-plan:{name}") from None
    if info(location(name, scope)) is not None:
        return [{"field": field, "default": None, "optional": False} for field in load(name, scope)[0]]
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
    scope = target_scope(args, name)
    if args.type or args.fields:
        plan = parse_plan(args.fields or TYPES[args.type])
    else:
        plan = find_plan(name, scope) or parse_plan(TYPES["token"])
    require(settings.keys() <= {step["field"] for step in plan}, "unknown-field")
    for step in plan:
        step["default"] = settings.get(step["field"], step["default"])
    store(create=True)
    replace_file(location(name, scope, "pending"), json.dumps(plan).encode("ascii"))
    return {"prepared": name, **scope_row(scope), "fields": [step["field"] for step in plan],
            "hidden": [step["field"] for step in plan if step["field"] not in VISIBLE],
            "user_add_command": add_command(name, scope), "inbox_file": str(store() / "inbox" / f"{name}.txt")}


def update(args):
    """Change visible fields without asking for the secret again."""
    name = canonical(args.name)
    scope = find(name, args.project)
    fields, settings = load(name, scope)[0], visible_settings(args.set)
    require(settings and settings.keys() <= fields.keys(), f"unknown-field:{name}")
    save(name, {**fields, **settings}, scope)
    return {"updated": describe(name, scope)}


def move(args):
    """Move an entry, or one still being prepared, without entering its secret again."""
    name = canonical(args.name)
    kinds = ("secret", "pending")
    source = find(name, args.project, kinds)
    target = None if args.to_global else open_project(args.to_project)
    require(source != target, "already-there")
    require(all(info(location(name, target, kind)) is None for kind in kinds), f"already-exists:{name}")
    if info(location(name, source)) is not None:
        load(name, source)  # Refuse to move something that could not be used afterwards.
    for kind in kinds:
        if info(location(name, source, kind)) is not None:
            os.replace(location(name, source, kind), location(name, target, kind))
    note("move", [name], **log_scope(target))
    result = {"moved": name, **scope_row(target)}
    if info(location(name, target, "pending")) is not None:
        result["user_add_command"] = add_command(name, target)
    return result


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
    scope = project_id(args.project) if args.project else None
    print(text["project"].format(name, project_path(scope)) if scope else text["global"].format(name))
    current = {}
    if info(location(name, scope)) is not None:
        answer = input(text["replace"].format(name)).strip().lower()
        require(answer in ("y", "yes", "d", "da"), "kept-existing")
        try:
            current = load(name, scope)[0]
        except Refused:
            pass  # An unreadable entry can still be replaced in full.
    plan = parse_plan(TYPES[args.type]) if args.type else find_plan(name, scope) if current else None
    if plan is None and info(location(name, scope, "pending")) is not None:
        plan = find_plan(name, scope)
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
    save(name, fields, scope)
    print(text["saved"].format(name))


def read_text(path, limit=1024**2):
    entry = info(path)
    require(entry is not None, "file-not-found")
    require(plain(entry) and stat.S_ISREG(entry.st_mode) and entry.st_size <= limit, "unsuitable-file")
    try:
        return path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Refused("file-is-not-utf8") from None


def check_new(name, scope, replace):
    require(info(location(name, scope)) is None or replace, f"already-exists:{name} use --replace")


def describe(name, scope=None, record=None):
    record = record or load(name, scope)[1]
    row = {"name": name, **scope_row(scope), "usable": True, "visible": record["visible"],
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
    plugin = source.with_name(PLUGIN)
    if source != stable and info(plugin):
        replace_file(folder / PLUGIN, plugin.read_bytes())
    if info(plugin_target()) is not None:
        write_plugin()  # Keep an installed plugin in step with this version.
    windowless = Path(sys.executable).with_name("pythonw.exe")
    scheduler = windowless if WINDOWS and windowless.exists() else sys.executable
    return {"ready": True, "scheduler_python": str(scheduler), "language": language(),
            "vault": str(stable), "inbox": str(folder / "inbox"), "python": sys.executable,
            "protection": scheme, "encrypted": scheme != "file",
            **list_secrets(args)}


def save_secret(args):
    name = canonical(args.name)
    scope = target_scope(args, name)
    check_new(name, scope, args.replace)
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
    plan = find_plan(name, scope) or parse_plan(TYPES["token"])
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
    save(name, fields, scope)
    if not args.stdin:
        inbox.unlink()
    return {"saved": describe(name, scope)}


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
        chosen.setdefault(name, {})[field] = check(field, entries[key])
    require(all("value" not in f or len(f) == 1 for f in chosen.values()), "invalid-fields")
    places = {name: target_scope(args, name) for name in chosen}
    for name, scope in places.items():
        check_new(name, scope, args.replace)
    for name, fields in chosen.items():
        save(name, fields, places[name])
    return {"imported": [describe(name, scope) for name, scope in places.items()], "source": "unchanged"}


def origin(url):
    """Return the site part of an address the way a browser writes location.origin."""
    try:
        parts = urlsplit(url)
        host, port = (parts.hostname or "").rstrip("."), parts.port
        host = host if host.isascii() else host.encode("idna").decode("ascii")
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    host = f"[{host}]" if ":" in host else host
    default = {"http": 80, "https": 443}[parts.scheme]
    return f"{parts.scheme}://{host}" + (f":{port}" if port and port != default else "")


def login_fields(name, project, wanted):
    """Return the site an entry may be typed into and the requested values."""
    name = canonical(name)
    scope = find(name, project)
    fields = load(name, scope)[0]
    site = origin(fields.get("url", ""))
    require(site, f"no-web-address:{name}")
    require(wanted and wanted <= fields.keys(), f"unknown-field:{name}")
    return name, scope, site, {field: fields[field] for field in wanted}


def field_refs(items):
    """Read user=e1 password=e2, where each ref comes from a browser snapshot."""
    refs = {}
    for item in items:
        field, separator, ref = item.partition("=")
        require(separator and FIELD.fullmatch(field) and field not in refs
                and re.fullmatch(r"[a-z]{0,2}[0-9]{0,4}[a-z][0-9]{1,8}", ref), "use field=ref from a snapshot")
        refs[field] = ref
    return refs


def browse_command():
    """Find OpenCode Browse. A copy in the current project must never receive a password."""
    file = "browse.exe" if WINDOWS else "browse"
    # The installer on macOS and Linux honors XDG_BIN_HOME. Jobs may lack both folders in PATH.
    folders = [Path(os.environ["XDG_BIN_HOME"])] if os.environ.get("XDG_BIN_HOME") else []
    for folder in (*folders, Path.home() / ".local" / "bin"):
        if folder.is_absolute() and (folder / file).is_file():
            return [str(folder / file), "mcp", "--tools", "plain"]
    found = shutil.which("browse")
    require(found, "browse-not-installed")
    # samefile, because macOS and Windows accept the same folder in another letter case.
    require(not any(os.path.samefile(parent, Path.cwd()) for parent in Path(found).resolve().parents),
            "browse-found-inside-this-folder")
    return [found, "mcp", "--tools", "plain"]


class Browse:
    """Minimal MCP client. Values travel through a private pipe, not the command line."""

    def __init__(self):
        self.child = subprocess.Popen(browse_command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL,
                                      creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0)
        self.count = 0
        self.timer = threading.Timer(BROWSE_SECONDS, self.child.kill)
        self.timer.daemon = True
        self.timer.start()

    def __enter__(self):
        try:
            self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                        "clientInfo": {"name": "secrets-vault", "version": "1"}})
            self.send({"method": "notifications/initialized"})
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        self.timer.cancel()
        for close in (self.child.stdin.close, self.child.kill, self.child.wait, self.child.stdout.close):
            try:
                close()
            except OSError:
                pass

    def send(self, message):
        self.child.stdin.write(json.dumps({"jsonrpc": "2.0", **message}).encode("ascii") + b"\n")
        self.child.stdin.flush()

    def request(self, method, params):
        self.count += 1
        try:
            self.send({"id": self.count, "method": method, "params": params})
            for line in self.child.stdout:
                reply = json.loads(line)
                if reply.get("id") == self.count and "method" not in reply:
                    require("result" in reply, "browse-refused")
                    return reply["result"]
        except (OSError, ValueError, AttributeError):
            pass
        raise Refused("browse-did-not-answer")

    def tool(self, name, arguments):
        return self.request("tools/call", {"name": name, "arguments": arguments})


def filled_in(browser, tab, ref, field, value):
    """Compare lengths only, so the value never comes back. A page may reformat a visible field."""
    seen = browser.tool("eval", {"tab": tab, "ref": ref, "expression": "(el) => (el.value || '').length"})
    length = (seen.get("structuredContent") or {}).get("value")
    if seen.get("isError") or type(length) not in (int, float):
        return False
    return length > 0 if field in VISIBLE else length == len(value.encode("utf-16-le")) // 2


def fill(args):
    """Type an entry into a login page open in OpenCode Browse, only on the site it belongs to."""
    refs = field_refs(args.fields)
    name, scope, site, values = login_fields(args.name, args.project, refs.keys())
    tab = int(args.tab) if args.tab.isdigit() else args.tab
    with Browse() as browser:
        for field, ref in refs.items():
            # This runs in the element's own frame, in a world the page cannot reach.
            seen = browser.tool("eval", {"tab": tab, "ref": ref, "expression":
                                         "(el) => location.origin + ' ' + (el.type || '')"})
            answer = (seen.get("structuredContent") or {}).get("value")
            require(not seen.get("isError") and type(answer) is str, "take-a-new-snapshot")
            page, _, kind = answer.partition(" ")
            require(page == site, f"wrong-site:{name} belongs to {site}")
            require(field in VISIBLE or kind == "password", f"not-a-password-field:{field}")
        # Refs die with their page, so a navigation after the check cannot receive the values.
        # Browse can report success for a field that stayed empty, so look and try once more.
        missing = list(refs)
        for _ in range(2):
            done = browser.tool("fill", {"tab": tab, "fields": [{"ref": refs[field], "value": values[field]}
                                                                for field in missing]})
            if done.get("isError"):
                break
            missing = [field for field in refs if not filled_in(browser, tab, refs[field], field, values[field])]
            if not missing:
                break
    note("fill", [name], site=site, ok=not missing, **log_scope(scope))
    require(not missing, f"fill-failed:{','.join(missing)}. Take a new snapshot")
    return {"filled": sorted(refs), "name": name, "site": site}


def hand(args):
    """Give the OpenCode plugin values it can read and an accidental call cannot.

    The caller sends random bytes on standard input and gets the values combined with them, so
    nothing readable is printed. This prevents accidents. It is no barrier against a hostile program.
    """
    key = sys.stdin.buffer.read(2 * MAX_LENGTH * 4 * MAX_FIELDS)
    name, scope, site, values = login_fields(args.name, args.project, set(args.fields))
    require(args.origin == site, f"wrong-site:{name} belongs to {site}")
    raw = json.dumps({"values": values, "masks": list(secrets_in(name, values).values()),
                      "secret": sorted(values.keys() - VISIBLE)}).encode("ascii")
    require(len(key) >= len(raw) and len(set(key[:64])) > 16, "random-key-required")
    note("fill", [name], site=site, **log_scope(scope))
    return {"name": name, "site": site,
            "sealed": base64.b64encode(bytes(a ^ b for a, b in zip(raw, key))).decode("ascii")}


def plugin_target():
    config = os.environ.get("XDG_CONFIG_HOME")
    base = Path(config) if config else Path.home() / ".config"
    return base / "opencode" / "plugins" / "secrets-vault-browser.js"


def write_plugin():
    source = store() / PLUGIN
    require(info(source) is not None, "run-start-from-the-skill-first")
    settings = json.dumps({"python": sys.executable, "vault": str(store() / "vault.py")})
    text = read_text(source).replace("const SETTINGS = null", f"const SETTINGS = {settings}", 1)
    target = plugin_target()
    if info(target) is None or read_text(target) != text:
        target.parent.mkdir(parents=True, exist_ok=True)
        replace_file(target, text.encode("utf-8"))
    return target


def opencode(args):
    """Add or remove the plugin that lets OpenCode's own browser use the vault."""
    if args.action == "remove":
        plugin_target().unlink(missing_ok=True)
        return {"removed": str(plugin_target())}
    require(plugin_target().parent.parent.is_dir(), "opencode-not-found")
    return {"installed": str(write_plugin()), "tool": "tools.vault.fill",
            "next": "if the tool is missing, ask the user to restart OpenCode once"}


def names_in(scope, kind="secret"):
    folder = place(scope)
    return sorted(path.stem.replace(f"{kind}-", "", 1) for path in folder.glob(f"{kind}-*.json"))


def list_secrets(args):
    """Show entries usable from here. Entries of other projects are only counted."""
    everything = getattr(args, "all", False)
    near = all_scopes() if everything else scopes(args.project)
    rows, waiting = [], []
    for scope in near:
        for name in names_in(scope):
            try:
                rows.append(describe(name, scope))
            except (Refused, OSError) as error:
                rows.append({"name": name, **scope_row(scope), "usable": False,
                             "error": str(error) if isinstance(error, Refused) else "storage-failure"})
        waiting += [{"name": name, **scope_row(scope), "user_add_command": add_command(name, scope)}
                    for name in names_in(scope, "pending")]
    result = {"secrets": rows}
    if waiting:
        result["waiting_for_user"] = waiting
    hidden = sum(len(names_in(scope)) for scope in all_scopes() if scope not in near)
    if hidden:
        result["entries_in_other_projects"] = hidden
    inbox = sorted(path.stem for path in (store() / "inbox").glob("*.txt"))
    if inbox:
        result["unsaved_inbox_files"] = inbox
    return result


def remove(args):
    name = canonical(args.name)
    scope = find(name, args.project, ("secret", "pending"))
    row = scope_row(scope)
    for kind in ("secret", "pending"):
        location(name, scope, kind).unlink(missing_ok=True)
    note("remove", [name], **log_scope(scope))
    return {"removed": name, **row}


def scan(args):
    """Look for stored values in files, for example before a commit. Git history is not read."""
    root = Path(args.root).resolve()
    require(root.is_dir(), "folder-not-found")
    folder = store()
    require(folder != root and folder not in root.parents, "choose-a-project-folder")
    finders, skipped = [], []
    for scope in all_scopes():
        values = {}
        for name in names_in(scope):
            try:
                values.update(secrets_in(name, load(name, scope)[0]))
            except Refused:
                skipped.append(name)
        if values:
            finders.append((scope_row(scope), Redactor(values)))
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
            for row, finder in finders:
                names = {finder.patterns[match].decode()[1:-1] for match in finder.regex.findall(content)}
                file = path.relative_to(root).as_posix()
                found += [{"file": file, "name": name, **row} for name in sorted(names)]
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


def run(items, command, output=None, project=None):
    require(items and command, "usage: run NAME[.FIELD][:VARIABLE] ... -- program [arguments]")
    names, variables, masks, used = [], {}, {}, set()
    for item in items:
        name, exposed, hidden, record, scope = select(item, project)
        require(not variables.keys() & exposed.keys(), "duplicate-variable")
        names.append(name)
        used.add(scope)
        variables.update(exposed)
        masks.update(hidden)
        warning = describe(name, scope, record).get("warning")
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
    if used != {None}:
        details["projects"] = sorted(scope for scope in used if scope)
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
        items, output, project = [], None, None
        try:
            usage = ("usage: run [--project FOLDER] [--output FILE] NAME[.FIELD][:VARIABLE] ... "
                     "-- program [arguments]")
            require("--" in argv, usage)
            split = argv.index("--")
            items, command = argv[1:split], argv[split + 1:]
            options = {}
            while items and items[0].startswith("--"):
                require(items[0] in ("--output", "--project") and items[0] not in options and len(items) > 2,
                        usage)
                options[items[0]], items = items[1], items[2:]
            project = options.get("--project")
            if "--output" in options:
                output = open(options["--output"], "ab")
            return run(items, command, output, project)
        except (Refused, OSError) as error:
            reply = {"error": str(error) if isinstance(error, Refused) else "cannot-start-or-read"}
            note("refused", [i for i in items if re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", i)], **reply)
            if isinstance(error, Missing):
                reply["next"] = "run prepare for this name and give the user the command it returns"
            report(reply, output)
            return RUN_FAILED
        finally:
            if output:
                output.close()

    parser = argparse.ArgumentParser(
        description=__doc__, epilog="run [--project FOLDER] [--output FILE] NAME[.FIELD][:VARIABLE] ... "
        "-- program [arguments]  "
        "starts a program with the named secrets in its environment")
    commands = parser.add_subparsers(dest="command", required=True)
    entry = commands.add_parser("start", help="prepare the vault and show what is available")
    entry.add_argument("--project", help="project folder, by default found from the current one")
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
    entry = commands.add_parser("move", help="make an entry global or tie it to a project")
    entry.add_argument("name")
    entry.add_argument("--project", help="where it is now, if not visible from the current folder")
    target = entry.add_mutually_exclusive_group(required=True)
    target.add_argument("--to-global", action="store_true")
    target.add_argument("--to-project", metavar="FOLDER")
    for name in ("prepare", "save", "import"):
        target = commands.choices[name].add_mutually_exclusive_group()
        target.add_argument("--global", dest="everywhere", action="store_true", help="usable in all projects")
        target.add_argument("--project", metavar="FOLDER", help="usable only in this project")
    entry = commands.add_parser("fill", help="type an entry into a login page in OpenCode Browse")
    entry.add_argument("name")
    entry.add_argument("fields", nargs="+", metavar="FIELD=REF", help="for example user=e1 password=e2")
    entry.add_argument("--tab", required=True)
    entry = commands.add_parser("hand", help="used by the OpenCode plugin")
    entry.add_argument("name")
    entry.add_argument("fields", nargs="+")
    entry.add_argument("--origin", required=True)
    entry = commands.add_parser("opencode", help="let the browser inside OpenCode use the vault")
    entry.add_argument("action", choices=("install", "remove"))
    for name in ("add", "update", "remove", "list", "fill", "hand"):
        commands.choices[name].add_argument("--project", metavar="FOLDER")
    commands.choices["list"].add_argument("--all", action="store_true", help="include other projects")
    args = parser.parse_args(argv)
    action = {"start": start, "add": add, "prepare": prepare, "update": update, "move": move, "save": save_secret,
              "import": import_file, "list": list_secrets, "remove": remove,
              "scan": scan, "log": show_log, "fill": fill, "hand": hand, "opencode": opencode}[args.command]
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
