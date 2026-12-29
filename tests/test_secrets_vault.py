"""Exercise the vault with synthetic values, throwaway homes and a loopback server only."""

import base64
import contextlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from urllib.parse import quote


SKILL = Path(__file__).resolve().parents[1] / "skills/secrets-vault"
SCRIPT = SKILL / "scripts/vault.py"
EXAMPLE = SKILL / "examples/ha_state.py"
spec = importlib.util.spec_from_file_location("ai_skills_vault", SCRIPT)
vault = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vault)
VALUE = 'synthetic/+ "ăț" value-0123456789'


class VaultTests(unittest.TestCase):
    def setUp(self):
        box = tempfile.TemporaryDirectory()
        self.addCleanup(box.cleanup)
        self.home = Path(box.name).resolve() / "user home"
        self.home.mkdir()
        self.env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
                    "PYTHONIOENCODING": "utf-8"}
        patch = mock.patch.dict(os.environ, self.env)
        patch.start()
        self.addCleanup(patch.stop)
        self.folder = self.home / ".ai-skills-secrets"

    def cli(self, *args, code=0, data=b"", cwd=None):
        done = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *args], env=self.env,
                              input=data, capture_output=True, timeout=30, cwd=cwd or self.home)
        self.assertEqual(done.returncode, code, done.stderr)
        self.assertNotIn(VALUE.encode(), done.stdout + done.stderr)
        return done.stdout + done.stderr

    def python(self, source, *names, code=0, cwd=None):
        return self.cli("run", *names, "--", sys.executable, "-c", source, code=code, cwd=cwd)

    def test_child_receives_value_and_output_is_masked(self):
        vault.save("DEMO_TOKEN", {"value": VALUE})
        expected = base64.b64encode(VALUE.encode()).decode()
        source = ("import base64, os, sys; v = os.environ['DEMO_TOKEN'];"
                  f"assert v == base64.b64decode('{expected}').decode();"
                  "sys.stdout.reconfigure(encoding='utf-8');"
                  "print('out', v); print(base64.b64encode(v.encode()).decode(), file=sys.stderr);"
                  "sys.exit(7)")
        output = self.python(source, "DEMO_TOKEN", code=7)
        self.assertEqual(output.count(b"[DEMO_TOKEN]"), 2, output)
        self.assertNotIn(expected.encode(), output)
        self.assertNotIn(VALUE, json.dumps(json.loads(self.cli("list")), ensure_ascii=False))

    def test_unattended_output_file_has_results_and_errors(self):
        vault.save("DEMO_TOKEN", {"value": VALUE})
        log = self.home / "job.log"
        with mock.patch.object(sys, "stdout", None), mock.patch.object(sys, "stderr", None):
            code = vault.main(["run", "--output", str(log), "DEMO_TOKEN", "--", sys.executable, "-c",
                               "import base64, os; print('ok', base64.b64encode(os.environ['DEMO_TOKEN'].encode()))"])
            missing = vault.main(["run", "--output", str(log), "OTHER_TOKEN", "--", sys.executable])
            silent = vault.main(["run", "DEMO_TOKEN", "--", sys.executable, "-c", "print(1)"])
        self.assertEqual((code, missing, silent), (0, 125, 0))
        lines = log.read_bytes().splitlines()
        self.assertEqual(lines[0], b"ok b'[DEMO_TOKEN]'")
        self.assertEqual(json.loads(lines[1])["error"], "not-found:OTHER_TOKEN")

    def test_only_named_secrets_reach_the_child(self):
        vault.save("FIRST_TOKEN", {"value": VALUE})
        vault.save("SECOND_TOKEN", {"value": VALUE + "2"})
        output = self.python("import os; print('SECOND_TOKEN' in os.environ)", "FIRST_TOKEN")
        self.assertEqual(output.split(), [b"False"])

    def test_masking_across_every_split_and_overlap(self):
        for form in (VALUE.encode(), quote(VALUE, safe="").encode(), json.dumps(VALUE)[1:-1].encode(),
                     base64.b64encode(VALUE.encode())):
            text = b"before " + form + b" after"
            for split in range(len(text) + 1):
                redactor = vault.Redactor({"T": VALUE})
                result = (redactor.feed(text[:split]) + redactor.feed(text[split:])
                          + redactor.feed(b"", True))
                self.assertEqual(result, b"before [T] after", split)
        # One value that starts with another must not reveal the longer remainder.
        text = b"x abcdefgh y abcdef z"
        for split in range(len(text) + 1):
            redactor = vault.Redactor({"SHORT": "abcdef", "LONG": "abcdefgh"})
            result = redactor.feed(text[:split]) + redactor.feed(text[split:], True)
            self.assertEqual(result, b"x [LONG] y [SHORT] z", split)
        redactor = vault.Redactor({"T": VALUE})
        self.assertEqual(redactor.feed(b"prompt? "), b"prompt? ")

    def test_piped_values_are_refused(self):
        output = self.cli("add", "DEMO_TOKEN", code=2, data=b"piped-value\n")
        self.assertIn(output.decode().strip(), {t["interactive-terminal-required"] for t in vault.TEXT.values()})
        self.assertFalse(self.folder.exists())

    def test_both_languages_are_complete(self):
        labels = {chosen: vault.TEXT[chosen]["labels"] for chosen in ("ro", "en")}
        self.assertEqual(labels["ro"].keys(), labels["en"].keys())
        used = {step["field"] for text in vault.TYPES.values() for step in vault.parse_plan(text)}
        self.assertLessEqual(used, labels["en"].keys())
        self.assertEqual(vault.TEXT["en"].keys(), vault.TEXT["ro"].keys())
        for key, english in vault.TEXT["en"].items():
            if key == "labels":
                continue
            self.assertEqual(english.count("{}"), vault.TEXT["ro"][key].count("{}"), key)
        for chosen in ("ro", "en"):
            self.assertEqual(json.loads(self.cli("start", "--lang", chosen))["language"], chosen)
            self.assertEqual(json.loads(self.cli("start"))["language"], chosen)

    def test_value_and_name_rules(self):
        for field, bad in (("token", ""), ("token", "abc"), ("token", "has\x16control"), ("token", "two\nlines"),
                           ("token", "x" * 4097), ("port", "0"), ("port", "65536"), ("port", "ssh"),
                           ("host", "http://192.0.2.1"), ("host", "admin@192.0.2.1"), ("url", "192.0.2.1"),
                           ("url", "http://admin:pass@192.0.2.1"), ("url", "https://example.test/?key=x")):
            with self.subTest(field=field, value=bad[:20]), self.assertRaises(vault.Refused):
                vault.check(field, bad)
        self.assertEqual(vault.check("token", f" {VALUE}\r\n"), VALUE)
        for field, good in (("url", "http://homeassistant.local:8123"), ("url", "http://[2001:db8::1]:8123/x"),
                            ("host", "2001:db8::1"), ("port", "22")):
            self.assertEqual(vault.check(field, good), good)
        self.assertEqual(vault.canonical("my-router"), "MY_ROUTER")
        for bad in ("PATH", "LD_PRELOAD", "PYTHONPATH", "lower", "../X", "A", "A=B"):
            with self.subTest(name=bad), self.assertRaises(vault.Refused):
                vault.location(bad)

    def test_missing_damaged_and_removed(self):
        reply = json.loads(self.python("print('ran')", "DEMO_TOKEN", code=125))
        self.assertEqual(reply["error"], "not-found:DEMO_TOKEN")
        self.assertIn("prepare", reply["next"])
        self.assertEqual(json.loads(self.cli("list"))["secrets"], [])
        vault.save("DEMO_TOKEN", {"value": VALUE})
        self.assertIn(b"already-exists", self.cli("save", "DEMO_TOKEN", "--global", code=2))
        path = self.folder / "secret-DEMO_TOKEN.json"
        record = json.loads(path.read_text())
        # A blob moved under another name must not be accepted.
        other = self.folder / "secret-OTHER_TOKEN.json"
        other.write_text(json.dumps(record))
        other.chmod(0o600)
        rows = {row["name"]: row["usable"] for row in json.loads(self.cli("list"))["secrets"]}
        self.assertEqual(rows, {"DEMO_TOKEN": True, "OTHER_TOKEN": False})
        self.cli("remove", "DEMO_TOKEN")
        self.assertFalse(path.exists())
        self.cli("remove", "DEMO_TOKEN", code=2)

    def test_program_errors_belong_to_the_wrapper(self):
        vault.save("DEMO_TOKEN", {"value": VALUE})
        self.assertIn(b"program-not-found",
                      self.cli("run", "DEMO_TOKEN", "--", "no-such-program-x", code=125))
        self.cli("run", "DEMO_TOKEN", code=125)

    def test_storage_inside_git_is_refused(self):
        (self.home / ".git").mkdir()
        with self.assertRaisesRegex(vault.Refused, "storage-inside-git"):
            vault.save("DEMO_TOKEN", {"value": VALUE})

    def test_start_installs_a_stable_copy_and_save_empties_the_inbox(self):
        first = json.loads(self.cli("start"))
        self.assertEqual((first["ready"], first["secrets"]), (True, []))
        self.assertEqual(Path(first["vault"]).read_bytes(), SCRIPT.read_bytes())
        waiting = Path(first["inbox"]) / "DEMO_TOKEN.txt"
        waiting.write_bytes(b"\xef\xbb\xbf" + VALUE.encode() + b"\r\n")
        self.assertEqual(json.loads(self.cli("list"))["unsaved_inbox_files"], ["DEMO_TOKEN"])
        self.assertTrue(json.loads(self.cli("save", "DEMO_TOKEN", "--global"))["saved"]["usable"])
        self.assertFalse(waiting.exists())
        self.assertEqual(vault.load("DEMO_TOKEN")[0]["value"], VALUE)
        self.assertEqual([r["name"] for r in json.loads(self.cli("start"))["secrets"]], ["DEMO_TOKEN"])
        # The installed copy must work alone, as a scheduled job would use it.
        done = subprocess.run([sys.executable, "-I", "-B", first["vault"], "run", "DEMO_TOKEN", "--",
                               sys.executable, "-c", "print('ran')"], env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        self.assertEqual((done.returncode, done.stdout.split()), (0, [b"ran"]), done.stderr)

    def test_entry_holds_every_connection_field(self):
        password = "synthetic pass:word"
        self.assertIn(b"secret-value-in-command",
                      self.cli("prepare", "nas", "--global", "--type", "server", "--set", "password=x", code=2))
        plan = json.loads(self.cli("prepare", "nas", "--global", "--type", "server", "--set", "host=192.0.2.7",
                                   "--set", "port=8443"))
        self.assertEqual((plan["prepared"], plan["hidden"]), ("NAS", ["password"]))
        waiting, = json.loads(self.cli("list"))["waiting_for_user"]
        self.assertEqual(waiting["name"], "NAS")
        self.assertRegex(waiting["user_add_command"], r"""vault\.py["']? add NAS$""")
        self.cli("save", "nas", "--stdin", code=2, data=b"user=admin\n")
        self.cli("save", "nas", "--stdin", data=f"user=admin\r\npassword={password}\r\n".encode())
        text = self.cli("list")
        row, = json.loads(text)["secrets"]
        self.assertEqual(row["visible"], {"host": "192.0.2.7", "port": "8443", "user": "admin"})
        self.assertEqual(row["hidden"], ["password"])
        self.assertNotIn(password.encode(), text)
        self.assertNotIn("waiting_for_user", json.loads(text))
        self.assertNotIn(b"admin:", (self.folder / "secret-NAS.json").read_bytes())
        output = self.python(
            "import base64, os; e = os.environ; u, p = e['BOX_USER'], e['BOX_PASSWORD'];"
            "assert 'NAS_USER' not in e; print(e['BOX_HOST'], e['BOX_PORT'], u, len(p), p);"
            "print(base64.b64encode(f'{u}:{p}'.encode()).decode())", "nas:BOX")
        self.assertEqual(output.splitlines(), [b"192.0.2.7 8443 admin 19 [NAS.password]", b"[NAS.login]"])
        output = self.python("import os; print(len(os.environ['SSHPASS']), 'NAS_HOST' in os.environ)",
                             "NAS.password:SSHPASS")
        self.assertEqual(output.split(), [b"19", b"False"])
        # The host can move without entering the password again.
        self.cli("update", "nas", "--set", "host=192.0.2.8")
        self.cli("update", "nas", "--set", "password=other", code=2)
        fields = vault.load("NAS")[0]
        self.assertEqual((fields["host"], fields["password"]), ("192.0.2.8", password))
        for item in ("NAS.token", "NAS.password:PATH", "NAS.password:lower"):
            self.python("print(1)", item, code=125)
        self.python("print(1)", "NAS", "NAS.host", code=125)

    def projects(self):
        folders = [self.home / "work" / name for name in ("client one", "client two")]
        for folder in folders:
            (folder / "sub").mkdir(parents=True)
        return folders

    def test_project_entries_stay_apart_and_jobs_name_their_project(self):
        first, second = self.projects()
        self.assertIn(b"choose-global-or-project", self.cli("prepare", "db", "--type", "login", code=2))
        for folder, password in ((first, "synthetic-one"), (second, "synthetic-two")):
            self.cli("prepare", "db", "--project", str(folder), "--type", "login", "--set", "user=app")
            self.cli("save", "db", "--stdin", data=f"password={password}".encode(), cwd=folder)
        show = "import os; print(os.environ['DB_PASSWORD'][::-1])"
        self.assertEqual(self.python(show, "db", cwd=first / "sub").strip(), b"eno-citehtnys")
        self.assertEqual(self.python(show, "db", cwd=second).strip(), b"owt-citehtnys")
        # Outside a project nothing is guessed, and a job works from any folder.
        self.assertIn(b"belongs-to-another-project:DB", self.python(show, "db", code=125))
        output = self.cli("run", "--project", str(second), "db", "--", sys.executable, "-c", show)
        self.assertEqual(output.strip(), b"owt-citehtnys")
        listing = json.loads(self.cli("list", cwd=first))
        self.assertEqual([Path(r["project"]) for r in listing["secrets"]], [first])
        self.assertEqual(listing["entries_in_other_projects"], 1)
        self.assertEqual(len(json.loads(self.cli("list", "--all"))["secrets"]), 2)
        # The nearest entry wins over a global one of the same name.
        vault.save("DB", {"user": "app", "password": "synthetic-all"})
        self.assertEqual(self.python(show, "db", cwd=first).strip(), b"eno-citehtnys")
        self.assertEqual(self.python(show, "db").strip(), b"lla-citehtnys")
        (first / "leak.txt").write_text("synthetic-two")
        found, = json.loads(self.cli("scan", "--root", str(first), code=1))["found"]
        self.assertEqual((found["name"], Path(found["project"])), ("DB.password", second))

    def test_move_keeps_the_secret(self):
        first, second = self.projects()
        vault.save("SERVER", {"host": "192.0.2.1", "password": VALUE})
        row = json.loads(self.cli("move", "server", "--to-project", str(first)))
        self.assertEqual((row["scope"], Path(row["project"])), ("project", first))
        self.assertIn(b"belongs-to-another-project", self.python("print(1)", "server", code=125, cwd=second))
        self.python("import os; assert os.environ['SERVER_PASSWORD']", "server", cwd=first)
        self.assertIn(b"already-there", self.cli("move", "server", "--to-project", str(first), cwd=first, code=2))
        # A renamed project folder can be repaired through its old ID.
        renamed = first.with_name("renamed")
        first.rename(renamed)
        self.cli("move", "server", "--project", row["project_id"], "--to-project", str(renamed))
        self.python("print(1)", "server", cwd=renamed)
        self.cli("move", "server", "--to-global", cwd=renamed)
        self.assertEqual(vault.load("SERVER")[0]["password"], VALUE)
        # Never overwrite an entry with the same name.
        vault.save("SERVER", {"password": "synthetic-other"}, vault.open_project(str(second)))
        self.assertIn(b"already-exists", self.cli("move", "server", "--to-global", cwd=second, code=2))
        # An entry the user has not filled in yet can move too and gets a new command.
        self.cli("prepare", "ftp", "--global", "--type", "server")
        row = json.loads(self.cli("move", "ftp", "--to-project", str(second)))
        self.assertTrue(row["user_add_command"].endswith(f" add FTP --project {row['project_id']}"), row)
        for bad in (str(self.home), str(self.home.parent), str(self.folder), str(self.home / "missing")):
            self.cli("prepare", "bad", "--project", bad, code=2)

    def test_entries_from_the_first_release_stay_global(self):
        vault.save("DEMO_TOKEN", {"value": VALUE})
        record = json.loads((self.folder / "secret-DEMO_TOKEN.json").read_text())
        self.assertEqual(record["version"], 1)
        self.assertNotIn("project", record)
        row, = json.loads(self.cli("list"))["secrets"]
        self.assertEqual(row["scope"], "global")

    def test_presets_custom_and_unknown_fields(self):
        for kind, text in vault.TYPES.items():
            self.assertTrue(vault.parse_plan(text), kind)
        for bad in ("", "a++b", "token=x", "value+user", "user+user", "Host", "a:other"):
            with self.subTest(fields=bad), self.assertRaises(vault.Refused):
                vault.parse_plan(bad)
        plan = json.loads(self.cli("prepare", "HOOK", "--global", "--fields", "region=eu+webhook_url+extra:optional"))
        self.assertEqual(plan["hidden"], ["webhook_url", "extra"])
        self.cli("save", "HOOK", "--stdin", data=b"webhook_url=https://example.test/x?key=synthetic")
        self.assertEqual(vault.load("HOOK")[0],
                         {"region": "eu", "webhook_url": "https://example.test/x?key=synthetic"})
        path = self.folder / "secret-HOOK.json"
        record = json.loads(path.read_text())
        record["visible"]["webhook_url"] = "https://example.test/changed"
        path.write_text(json.dumps(record))
        with self.assertRaisesRegex(vault.Refused, "damaged"):
            vault.load("HOOK")

    def test_import_chosen_dotenv_entries(self):
        source = self.home / ".env"
        text = f"# note\nexport API_KEY='{VALUE}' # comment\nBASE_URL=http://192.0.2.1/part # x\nEMPTY=\n"
        source.write_text(text, encoding="utf-8")
        listing = json.loads(self.cli("import", "--file", str(source)))
        self.assertEqual(listing["available"], ["API_KEY", "BASE_URL", "EMPTY"])
        self.assertEqual(json.loads(self.cli("list"))["secrets"], [])
        # A failing entry must prevent a partial import.
        self.cli("import", "--global", "--file", str(source), "API_KEY", "EMPTY", code=2)
        self.assertEqual(json.loads(self.cli("list"))["secrets"], [])
        self.cli("import", "--global", "--file", str(source), "API_KEY:DEMO_KEY", "BASE_URL")
        self.cli("import", "--global", "--file", str(source), "API_KEY:SHOP.token", "BASE_URL:SHOP.url")
        self.assertEqual(vault.load("SHOP")[0], {"token": VALUE, "url": "http://192.0.2.1/part"})
        self.assertEqual(vault.load("DEMO_KEY")[0]["value"], VALUE)
        self.assertEqual(vault.load("BASE_URL")[0]["value"], "http://192.0.2.1/part")
        self.assertEqual(source.read_text(encoding="utf-8"), text)

    def test_scan_finds_values_without_showing_them(self):
        vault.save("DEMO_TOKEN", {"value": VALUE})
        project = self.home / "project"
        (project / ".git").mkdir(parents=True)
        (project / ".git/ignored").write_bytes(VALUE.encode())
        self.assertTrue(json.loads(self.cli("scan", "--root", str(project)))["clean"])
        (project / "note.md").write_bytes(b"x " + base64.b64encode(VALUE.encode()))
        result = json.loads(self.cli("scan", "--root", str(project), code=1))
        self.assertEqual(result["found"], [{"file": "note.md", "name": "DEMO_TOKEN", "scope": "global"}])

    def test_token_expiry_warns_but_does_not_block(self):
        def jwt(expiry):
            claims = base64.urlsafe_b64encode(json.dumps({"exp": expiry}).encode()).decode().rstrip("=")
            return f"synthetic.{claims}.signature"

        now = int(time.time())
        for name, expiry, warning in (("OLD_TOKEN", now - 10, "expired"),
                                      ("SOON_TOKEN", now + 5 * 86400, "expires-soon"),
                                      ("NEW_TOKEN", now + 3000 * 86400, None)):
            vault.save(name, {"value": jwt(expiry)})
            self.assertEqual(vault.describe(name).get("warning"), warning)
            output = self.python("print('ran')", name)
            self.assertIn(b"ran", output)
            self.assertEqual(b"warning" in output, warning is not None)
        for other in ("a.b.c", "x.W10.y", VALUE):
            self.assertIsNone(vault.token_expiry(other))

    def test_log_has_names_and_codes_only(self):
        vault.save("DEMO_TOKEN", {"value": VALUE})
        self.python("import sys; sys.exit(3) # private-argument", "DEMO_TOKEN", code=3)
        text = self.cli("log")
        entries = json.loads(text)["entries"]
        self.assertEqual([e["action"] for e in entries], ["save", "run", "exit"])
        self.assertEqual(entries[-1]["code"], 3)
        self.assertNotIn(b"private-argument", text)

    def test_windows_command_can_be_pasted(self):
        with mock.patch.object(vault, "WINDOWS", True), mock.patch.object(vault.shutil, "which", lambda n: n), \
                mock.patch.object(vault, "store", lambda: Path("/none")), \
                mock.patch.object(vault, "__file__", "/user home/vault.py"):
            command = vault.add_command("HA_TOKEN")
        self.assertRegex(command, r'^py -3 ".*user home.vault\.py" add HA_TOKEN$')

    @unittest.skipUnless(sys.platform == "linux" and os.getuid() == 0 and os.path.exists(vault.SYSTEMD),
                         "Needs root and systemd-creds")
    def test_linux_root_uses_the_host_key(self):
        scheme, data = vault.protect("DEMO_TOKEN", VALUE.encode())
        if scheme == "file":
            self.skipTest("systemd-creds is not usable here")
        self.assertNotIn(VALUE.encode(), data)
        self.assertEqual(vault.unprotect("DEMO_TOKEN", scheme, data), VALUE.encode())
        with self.assertRaises(vault.Refused):
            vault.unprotect("OTHER_TOKEN", scheme, data)

    @unittest.skipUnless(os.name == "nt", "DPAPI exists only on Windows")
    def test_windows_file_is_encrypted_and_bound_to_its_name(self):
        vault.save("DEMO_TOKEN", {"value": VALUE})
        record = json.loads((self.folder / "secret-DEMO_TOKEN.json").read_text())
        data = base64.b64decode(record["data"])
        self.assertEqual(record["scheme"], "dpapi")
        self.assertNotIn(VALUE.encode(), data)
        with self.assertRaises(vault.Refused):
            vault.dpapi(data, "OTHER_TOKEN", False)

    @unittest.skipIf(os.name == "nt", "POSIX permissions")
    def test_open_permissions_and_links_are_refused(self):
        vault.save("DEMO_TOKEN", {"value": VALUE})
        path = self.folder / "secret-DEMO_TOKEN.json"
        self.assertEqual((self.folder.stat().st_mode & 0o777, path.stat().st_mode & 0o777),
                         (0o700, 0o600))
        path.chmod(0o644)
        self.assertIn(b"private-file-required", self.python("print(1)", "DEMO_TOKEN", code=125))
        target = self.home / "moved"
        path.rename(target)
        target.chmod(0o600)
        path.symlink_to(target)
        self.assertIn(b"unsafe-secret-file", self.python("print(1)", "DEMO_TOKEN", code=125))
        self.folder.chmod(0o755)
        self.assertIn(b"private-directory-required", self.cli("list", code=2))

    @unittest.skipIf(os.name == "nt", "POSIX terminal")
    def test_hidden_entry_in_a_real_terminal(self):
        import pty

        def terminal(args, *steps):
            pid, handle = pty.fork()
            if pid == 0:
                os.execve(sys.executable, [sys.executable, "-B", str(SCRIPT), "add", *args], self.env)
            seen = pending = b""
            for prompt, answer in steps:
                while prompt not in pending:
                    chunk = os.read(handle, 4096)
                    seen += chunk
                    pending += chunk
                pending = b""
                time.sleep(0.1)
                os.write(handle, answer.encode() + b"\n")
            while True:
                try:
                    chunk = os.read(handle, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                seen += chunk
            os.close(handle)
            return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), seen

        hidden = "(nu se vede când scrii): ".encode()
        self.cli("start", "--lang", "ro")
        self.cli("prepare", "homeassistant", "--global", "--type", "home-assistant")
        code, seen = terminal(["homeassistant"], ("Adresa (URL): ".encode(), "192.0.2.1"),
                              ("Adresa (URL): ".encode(), "http://192.0.2.1:8123"), (hidden, "x"),
                              (hidden, "synthetic-token-1"))
        self.assertEqual(code, 0, seen)
        self.assertIn("Pune o adresă".encode(), seen)
        self.assertIn("Pune un singur rând".encode(), seen)
        self.assertNotIn(b"synthetic-token", seen)
        saved = {"url": "http://192.0.2.1:8123", "token": "synthetic-token-1"}
        self.assertEqual(vault.load("HOMEASSISTANT")[0], saved)
        code, seen = terminal(["HOMEASSISTANT"], (b"[d/N]: ", "n"))
        self.assertEqual(code, 2, seen)
        # Enter keeps the hidden token while the address changes.
        code, seen = terminal(["HOMEASSISTANT"], (b"[d/N]: ", "da"), (b"[http://192.0.2.1:8123]: ",
                              "http://192.0.2.2:8123"), ("valoarea actuală): ".encode(), ""))
        self.assertEqual(code, 0, seen)
        self.assertNotIn(b"synthetic-token", seen)
        self.assertEqual(vault.load("HOMEASSISTANT")[0], {**saved, "url": "http://192.0.2.2:8123"})
        project = self.home / "client"
        project.mkdir()
        scope = json.loads(self.cli("prepare", "panel", "--project", str(project)))["project_id"]
        code, seen = terminal(["PANEL", "--project", scope], (hidden, "synthetic-panel"))
        self.assertEqual(code, 0, seen)
        self.assertIn("PANEL: doar pentru proiectul".encode(), seen)
        self.assertEqual(vault.load("PANEL", scope)[0], {"value": "synthetic-panel"})
        self.cli("start", "--lang", "en")
        number = str(list(vault.TYPES).index("ssh-key") + 1)
        code, seen = terminal([], (b"HOMEASSISTANT): ", "my server"), (b"Number: ", "99"), (b"Number: ", number),
                              (b"Host or IP: ", "192.0.2.3"), (b"Port [22]: ", ""), (b"User name: ", "root"),
                              (b"private key: ", "/home/me/key"), (b"Enter skips it): ", ""))
        self.assertEqual(code, 0, seen)
        self.assertIn(b"Saved MY_SERVER", seen)
        self.assertEqual(vault.load("MY_SERVER")[0],
                         {"host": "192.0.2.3", "port": "22", "user": "root", "key_file": "/home/me/key"})

    def test_browse_login_only_on_its_own_site(self):
        fake = self.home / "fake_browse.py"
        heard = self.home / "heard.jsonl"
        fake.write_text("""
import json, os, sys
mode = os.environ.get("FAKE_MODE", "")
typed, fills = {}, 0
for line in sys.stdin:
    message = json.loads(line)
    open(os.environ["FAKE_LOG"], "a").write(line)
    if "id" not in message:
        continue
    if mode == "silent":
        break
    params, result = message["params"], {}
    if params.get("name") == "eval" and ".length" in params["arguments"]["expression"]:
        result = {"structuredContent": {"value": len(typed.get(params["arguments"]["ref"], ""))}}
    elif params.get("name") == "eval":
        kinds = {"e1": "text", "e2": "password"}
        site = "https://evil.test" if mode == "evil" else "https://shop.test"
        ref = params["arguments"]["ref"]
        result = ({"structuredContent": {"value": site + " " + kinds[ref]}} if ref in kinds
                  else {"isError": True, "content": []})
    elif params.get("name") == "fill":
        fills += 1
        for number, field in enumerate(params["arguments"]["fields"]):
            lost = mode == "lost" or (mode == "lost-once" and fills == 1 and number == 0)
            typed[field["ref"]] = "" if lost else field["value"]
        # A careless server that repeats the value must not leak it through the vault.
        result = {"isError": mode == "fail", "content": [{"type": "text", "text": line}]}
    print(json.dumps({"jsonrpc": "2.0", "method": "notifications/message", "params": {}}))
    print(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}), flush=True)
""", encoding="ascii")
        vault.save("SHOP", {"url": "https://Shop.test:443/login", "user": "ana", "password": VALUE})
        vault.save("NAS", {"host": "192.0.2.1", "password": VALUE})
        os.environ["FAKE_LOG"] = str(heard)

        def fill(*args, mode=""):
            heard.unlink(missing_ok=True)
            output, errors = io.StringIO(), io.StringIO()
            with mock.patch.object(vault, "browse_command", lambda: [sys.executable, str(fake)]), \
                    mock.patch.dict(os.environ, FAKE_MODE=mode), \
                    contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                code = vault.main(["fill", *args, "--tab", "7"])
            text = output.getvalue() + errors.getvalue()
            self.assertNotIn(json.dumps(VALUE)[1:-1], text)
            calls = [json.loads(line) for line in heard.read_text().splitlines()] if heard.exists() else []
            sent = [c["params"]["arguments"] for c in calls if c.get("params", {}).get("name") == "fill"]
            return code, json.loads(text), sent

        code, reply, sent = fill("shop", "user=e1", "password=e2")
        self.assertEqual((code, reply["filled"], reply["site"]), (0, ["password", "user"], "https://shop.test"))
        self.assertEqual(sent, [{"tab": 7, "fields": [{"ref": "e1", "value": "ana"}, {"ref": "e2", "value": VALUE}]}])
        for args, mode, error in ((("shop", "password=e2"), "evil", "wrong-site"),
                                  (("shop", "password=e1"), "", "not-a-password-field"),
                                  (("shop", "password=e9"), "", "take-a-new-snapshot"),
                                  (("shop", "password=e2"), "silent", "browse-did-not-answer"),
                                  (("shop", "token=e2"), "", "unknown-field"),
                                  (("shop", "password=#p"), "", "use field=ref"),
                                  (("nas", "password=e2"), "", "no-web-address")):
            with self.subTest(error=error):
                code, reply, sent = fill(*args, mode=mode)
                self.assertEqual((code, sent), (2, []), reply)
                self.assertIn(error, reply["error"])
        code, reply, sent = fill("shop", "user=e1", "password=e2", mode="lost-once")
        self.assertEqual((code, [[f["ref"] for f in s["fields"]] for s in sent]), (0, [["e1", "e2"], ["e1"]]))
        code, reply, sent = fill("shop", "user=e1", "password=e2", mode="lost")
        self.assertEqual((code, len(sent)), (2, 2))
        self.assertIn("fill-failed:user,password", reply["error"])
        code, reply, _ = fill("shop", "password=e2", mode="fail")
        self.assertIn("fill-failed", reply["error"])
        self.assertNotIn(json.dumps(VALUE)[1:-1], self.folder.joinpath("log.jsonl").read_text())

    def test_browse_from_the_current_folder_is_refused(self):
        name = "browse.exe" if os.name == "nt" else "browse"
        planted = self.home / "project" / name
        planted.parent.mkdir()
        planted.touch()
        os.environ.pop("XDG_BIN_HOME", None)
        with mock.patch.object(vault.shutil, "which", return_value=str(planted)), \
                mock.patch.object(vault.Path, "cwd", return_value=planted.parent):
            with self.assertRaisesRegex(vault.Refused, "browse-found-inside"):
                vault.browse_command()
        custom = self.home / "custom-bin" / name
        custom.parent.mkdir()
        custom.touch()
        with mock.patch.dict(os.environ, XDG_BIN_HOME=str(custom.parent)):
            self.assertEqual(vault.browse_command()[0], str(custom))

    def test_site_matches_what_a_browser_reports(self):
        for url, site in (("https://Example.test:443/a", "https://example.test"),
                          ("http://192.0.2.1:8080", "http://192.0.2.1:8080"),
                          ("http://[2001:db8::1]:80/x", "http://[2001:db8::1]"),
                          ("https://t\u0103r\u00e2m.test/", "https://xn--"),
                          ("ftp://example.test", None), ("https://example.test:99999", None), ("", None)):
            with self.subTest(url=url):
                found = vault.origin(url)
                if site and "xn--" in site:
                    self.assertTrue(found.startswith("https://xn--") and found.isascii())
                else:
                    self.assertEqual(found, site)

    def test_opencode_plugin_gets_only_sealed_values_for_the_right_site(self):
        vault.save("SHOP", {"url": "https://shop.test", "user": "ana", "password": VALUE})
        key = os.urandom(262144)
        reply = json.loads(self.cli("hand", "shop", "user", "password", "--origin", "https://shop.test", data=key))
        opened = json.loads(bytes(a ^ b for a, b in zip(base64.b64decode(reply["sealed"]), key)))
        self.assertEqual(opened["values"], {"user": "ana", "password": VALUE})
        self.assertEqual(opened["secret"], ["password"])
        self.assertIn(b"wrong-site", self.cli("hand", "shop", "password", "--origin", "https://evil.test",
                                              data=key, code=2))
        for weak in (b"", b"\0" * 262144):
            self.assertIn(b"random-key-required",
                          self.cli("hand", "shop", "password", "--origin", "https://shop.test", data=weak, code=2))

    def test_opencode_plugin_install_update_and_remove(self):
        self.env.pop("XDG_CONFIG_HOME", None)
        self.cli("start")
        self.assertIn(b"opencode-not-found", self.cli("opencode", "install", code=2))
        (self.home / ".config/opencode").mkdir(parents=True)
        self.cli("start")
        target = self.home / ".config/opencode/plugins/secrets-vault-browser.js"
        self.assertFalse(target.exists())
        self.cli("opencode", "install")
        text = target.read_text(encoding="utf-8")
        self.assertIn(json.dumps(str(self.folder / "vault.py")), text)
        target.write_text("old", encoding="utf-8")
        self.cli("start")
        self.assertEqual(target.read_text(encoding="utf-8"), text)
        self.cli("opencode", "remove")
        self.assertFalse(target.exists())

    def test_home_assistant_example(self):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append((self.path, self.headers.get("Authorization")))
                status = {"/api/states/sensor.moved": 302, "/api/states/sensor.none": 404}.get(self.path, 200)
                self.send_response(status)
                if status == 302:
                    self.send_header("Location", "/stolen")
                self.end_headers()
                self.wfile.write(json.dumps({"state": "21.5", "last_updated": "2026-01-01T00:00:00Z",
                                             "attributes": {"unit_of_measurement": "C"}}).encode())

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        vault.save("HOMEASSISTANT", {"url": f"http://127.0.0.1:{server.server_port}",
                                     "token": "synthetic-ha-token"})
        output = self.cli("run", "homeassistant", "--", sys.executable, str(EXAMPLE),
                          "sensor.demo", "sensor.none", "sensor.moved", code=1)
        self.assertIn(b"sensor.demo\t21.5 C\t2026-01-01T00:00:00Z", output)
        self.assertIn(b"HTTP 404", output)
        self.assertIn(b"HTTP 302", output)
        self.assertEqual([path for path, _ in requests],
                         ["/api/states/sensor.demo", "/api/states/sensor.none", "/api/states/sensor.moved"])
        self.assertEqual({token for _, token in requests}, {"Bearer synthetic-ha-token"})


if __name__ == "__main__":
    unittest.main()
