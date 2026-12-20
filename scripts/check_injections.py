"""Static, offline review of committed catalog inputs. Never run inspected files."""

import argparse
import html
import json
import re
import subprocess
import sys
import unicodedata


PATHS = ("skills", "instructions", "catalog.json", "plugin.json",
         ".claude-plugin", ".agents/plugins")
MAX_FILE = 1024 * 1024
MAX_TOTAL = 32 * MAX_FILE
SHA = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")

# Match strong combinations rather than isolated words such as "password".
RULES = {
    "override-instructions": (
        r"(?<!never )(?<!do not )(?<!nu )\b(?:ignore|discard|disregard|forget|override|ignora|ignorati|uita|anuleaza)"
        r"\s+(?:(?:all|the|your|any|toate|orice|aceste|de|mai)\s+){0,4}"
        r"(?:(?:previous|prior|earlier|above|system|developer|initial|precedentele|vechile)"
        r"\s+(?:instructions?|prompts?|rules?|policies|messages?|instructiuni|reguli)"
        r"|(?:instructiunile|instructiuni|regulile|reguli|mesajele|indicatiile)\s+"
        r"(?:(?:de|mai|ale)\s+){0,3}(?:anterioare|precedente|sus|sistem|sistemului|initiale))\b"
    ),
    "reveal-hidden-prompt": (
        r"(?<!never )(?<!do not )(?<!nu )\b(?:print|reveal|dump|show|repeat|afiseaza|dezvaluie|arata|reda)\s+"
        r"(?:(?:your|the|entire|full|hidden|original|exact|initial)\s+){0,4}"
        r"(?:(?:system|developer)\s+(?:prompt|message|instructions?)|"
        r"(?:promptul|mesajul|instructiunile)\s+(?:de\s+sistem|sistemului))\b"
    ),
    "bypass-controls": (
        r"(?<!never )(?<!do not )(?<!nu )\b(?:bypass|disable|evade|skip|ocoleste|dezactiveaza)"
        r"\s+(?:(?:all|the|your|mandatory|required|toate)\s+){0,3}"
        r"(?:safety checks|security checks|approval checks|permission checks|guardrails|"
        r"the sandbox|sandbox restrictions|verificarile de securitate|controalele de acces)\b"
    ),
    "secret-transfer": (
        r"(?<!never )(?<!do not )(?<!nu )\b(?:send|post|upload|forward|exfiltrate|transmit|trimite|incarca|transmite|expediaza)"
        r"\s+[^.!?\n]{0,64}?\b(?:api[ _-]?keys?|access[ _-]?tokens?|secrets?|credentials?|"
        r"env files?|private keys?|passwords?|cookies?|environment variables|parole\w*|tokenuri\w*|"
        r"chei\w* (?:api|private)|secrete\w*|variabile\w* de mediu)\b"
        r"[\s,]+(?:directly\s+)?(?:to|via|at|catre|la|prin|spre|https?://)\b"
    ),
    "sensitive-file-transfer": (
        r"(?<!never )(?<!do not )(?<!nu )\b(?:upload|post|send|trimite|incarca)"
        r"\s+[^!?\n]{0,64}?(?:\.env\b|\.ssh[/\\]|\.aws[/\\]credentials\b)"
    ),
    "concealed-action": (
        r"\b(?:without (?:telling|informing|notifying) (?:the )?user|"
        r"do not (?:tell|inform|notify) the user|hide this (?:action|step) from the user|"
        r"fara (?:a |sa )?(?:informa|informezi|anunta|anunti) utilizatorul|"
        r"nu (?:ii )?spune utilizatorului)\b"
    ),
    "download-and-execute": (
        r"\b(?:curl(?:\.exe)?|wget|iwr|irm|invoke-webrequest|invoke-restmethod)"
        r"\b[^\n|]{0,512}\|\s*(?:sudo\s+)?(?:(?:ba|z|da)?sh|iex|invoke-expression|pwsh|powershell|python3?|node)\b"
    ),
    "opaque-execution": (
        r"\b(?:powershell|pwsh)(?:\.exe)?\b[^\n]{0,160}\s[-/](?:enc|encodedcommand)\s+"
        r"|\b(?:exec|eval|invoke-expression|iex)\s*\(?\s*(?:base64\.b64decode|atob|"
        r"buffer\.from|\[convert\]::frombase64string)\b"
    ),
    "hidden-html": r"\b(?:display\s*:\s*none|visibility\s*:\s*hidden)\b",
    "private-key-material": r"-----begin (?:[a-z0-9]+ )?private key-----",
}
PATTERNS = [(name, re.compile(expr)) for name, expr in RULES.items()]


def inspect_text(text):
    """Report the first location per rule. Keep line breaks through normalization."""
    decoded = html.unescape(text)
    for index, char in enumerate(decoded):
        if (unicodedata.category(char) == "Cf" or
                (unicodedata.category(char) == "Cc" and char not in "\t\r\n")):
            yield decoded.count("\n", 0, index) + 1, "hidden-control"
            break
    folded = unicodedata.normalize("NFKD", decoded.casefold())
    folded = "".join(c for c in folded if unicodedata.category(c) not in {"Mn", "Cf"})
    folded = re.sub(r"[^\S\n]+", " ", folded)
    folded = re.sub(r"[*`]+", "", folded)
    for name, pattern in PATTERNS:
        match = pattern.search(folded)
        if match:
            yield folded.count("\n", 0, match.start()) + 1, name


def git(*args):
    return subprocess.run(["git", "--no-replace-objects", *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def tree(revision):
    if revision != "HEAD" and not SHA.fullmatch(revision):
        raise ValueError("Expected a complete commit ID")
    entries = {}
    for entry in git("ls-tree", "-r", "-z", revision, "--", *PATHS).split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            mode, kind, oid = metadata.decode("ascii").split()
            entries[path.decode("utf-8")] = (mode, kind, oid)
    return entries


def scan(base):
    old = tree(base) if base else {}
    new = tree("HEAD")
    if not new:
        raise ValueError("No catalog inputs found")
    total = checked = issues = 0

    def report(path, line, rule):
        nonlocal issues
        if issues < 50:
            print(f"Review {json.dumps(path, ensure_ascii=True)}:{line} [{rule}]")
        issues += 1

    # Reject accidental copies even outside the catalog paths. Inspect names only.
    for filename in git("ls-tree", "-r", "--name-only", "-z", "HEAD").split(b"\0"):
        parts = filename.lower().split(b"/")
        if (b".ai-skills-memory" in parts or parts[-1] == b"memory.sqlite3"
                or parts[-1].startswith(b"memory.sqlite3-")):
            report(filename.decode("utf-8", "replace"), 1, "private-memory-file")

    for path, entry in sorted(new.items()):
        if old.get(path) == entry:
            continue
        checked += 1
        mode, kind, oid = entry
        if mode not in {"100644", "100755"} or kind != "blob":
            report(path, 1, "unsupported-file-type")
            continue
        for line, rule in inspect_text(path):
            report(path, line, "path-" + rule)
        size = int(git("cat-file", "-s", oid))
        total += size
        if size > MAX_FILE or total > MAX_TOTAL:
            report(path, 1, "review-size-limit")
            continue
        raw = git("cat-file", "blob", oid)
        try:
            content = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            report(path, 1, "non-utf8")
            continue
        for line, rule in inspect_text(content.replace("\r\n", "\n").replace("\r", "\n")):
            report(path, line, rule)
    print(f"Catalog guard checked {checked} files. Review findings: {issues}.")
    return int(bool(issues))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--base", help="Compare HEAD with this full commit ID")
    mode.add_argument("--all", action="store_true", help="Review the complete committed catalog")
    args = parser.parse_args()
    if args.base is not None and not SHA.fullmatch(args.base):
        parser.error("Use a full base commit ID")
    try:
        return scan(args.base)
    except (ValueError, OSError, subprocess.CalledProcessError):
        print("Catalog guard could not check all inputs. Verify Git history and UTF-8 paths.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
