"""Exercise local job lifecycle with fake transports and a temporary workspace."""

import hashlib
import importlib.util
import json
from pathlib import Path
from subprocess import CompletedProcess
import tempfile
import unittest
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/openterminal/scripts/terminal.py"
SPEC = importlib.util.spec_from_file_location("terminal_under_test", SCRIPT)
terminal = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(terminal)
RUN = "00000000-0000-4000-8000-000000000001"
CID = "a" * 64


class TerminalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "task ș"
        self.root.mkdir()
        self.job = self.root / "job.json"
        self.job.write_text('{"commands":["example"]}', encoding="utf-8")
        self.manifest = self.root / "work" / "openterminal" / RUN / "manifest.json"
        self.docker = Mock(spec=terminal.DockerClient)
        self.docker.discover.return_value = dict(context="fixture", endpoint="unix:///tmp/example",
                                                 daemon_id="test-daemon")
        self.docker.image_info.return_value = {"id": "sha256:" + "b" * 64}
        self.docker.create.return_value = CID
        self.docker.start.return_value = 4321
        self.docker.stop_owned.return_value = {"stopped_verified": True, "errors": []}
        self.api = Mock()
        self.api.return_value.request.side_effect = [{"status": "ok"}, [], {}]

    def run_fake(self):
        return terminal.run_job(self.root, self.job, run_id=RUN, docker=self.docker,
                                api_factory=self.api)

    def test_remote_endpoint_rejected_before_daemon_call(self):
        raw = json.dumps([{"Endpoints": {"docker": {"Host": "ssh://example.invalid"}}}])
        runner = Mock(return_value=CompletedProcess([], 0, stdout=raw.encode()))
        client = terminal.DockerClient(runner=runner, env={})
        with self.assertRaises(terminal.TerminalError):
            client.discover("fixture")
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(runner.call_args.args[0], ["docker", "context", "inspect", "fixture"])

    def test_run_never_downloads_a_missing_image(self):
        self.docker.image_info.return_value = None
        result, code = self.run_fake()
        self.assertNotEqual(code, 0)
        self.assertIn("install", json.dumps(result))
        self.docker.ensure_image.assert_not_called()
        self.docker.create.assert_not_called()

    def test_invalid_transfers_and_duplicate_fields_never_start(self):
        (self.root / "source").write_bytes(b"fixture")
        entry = {"source": "source", "destination": "copy"}
        for raw in ['{"commands":["a"],"commands":["b"]}',
                    json.dumps({"commands": ["a"], "inputs": [entry, entry]}),
                    json.dumps({"commands": ["a"], "inputs": [dict(entry, destination="../out")]}),
                    json.dumps({"commands": ["a"], "exports": [dict(entry, destination="../out")]}),
                    json.dumps({"commands": ["a"], "exports": [entry, entry]})]:
            self.job.write_text(raw, encoding="utf-8")
            with self.assertRaises(terminal.TerminalError):
                self.run_fake()
        self.docker.discover.assert_not_called()

    def test_export_checks_hash_and_preserves_existing_file(self):
        data = b"original"
        expected = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        name = "out/raport ă.txt"
        with self.assertRaises(terminal.TerminalError):
            terminal.save_export(self.root, name, b"tampered", expected)
        self.assertFalse((self.root / name).exists())
        terminal.save_export(self.root, name, data, expected)
        with self.assertRaises(terminal.TerminalError):
            terminal.save_export(self.root, name, data, expected)
        self.assertEqual((self.root / name).read_bytes(), data)

    def test_uncertain_create_reconciles_identity_and_cleans_once(self):
        self.docker.create.side_effect = terminal.TerminalError("lost reply")
        self.docker.inspect.return_value = {"id": CID}
        manifest, code = self.run_fake()
        self.assertEqual(code, 1)
        self.assertEqual(manifest["container_id"], CID)
        self.docker.owned.assert_called_once_with(CID, manifest["labels"])
        self.docker.stop_owned.assert_called_once_with(CID, manifest["labels"])
        self.docker.start.assert_not_called()
        self.assertNotIn(self.docker.create.call_args.args[-1], self.manifest.read_text(encoding="utf-8"))
        manifest["labels"] = {}
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(terminal.TerminalError):
            terminal.cleanup_run(self.root, RUN, docker=self.docker)
        self.docker.stop_owned.assert_called_once()

    def test_daemon_change_prevents_cleanup(self):
        identity = self.docker.discover.return_value
        self.docker.discover.side_effect = [identity, terminal.TerminalError("changed")]
        self.docker.create.side_effect = terminal.TerminalError("lost reply")
        manifest, code = self.run_fake()
        self.assertEqual(code, 1)
        self.assertFalse(manifest["cleanup"]["stopped_verified"])
        self.docker.inspect.assert_not_called()
        self.docker.stop_owned.assert_not_called()

    def test_timeout_prevents_export_and_next_command(self):
        self.job.write_text(json.dumps({"commands": ["one", "two"],
            "exports": [{"source": "result", "destination": "out.txt"}]}), encoding="utf-8")
        with patch.object(terminal, "execute_command", return_value={"timed_out": True}) as fake:
            manifest, code = self.run_fake()
        fake.assert_called_once()
        self.assertEqual(code, 124)
        self.assertEqual(manifest["status"], "command_timed_out")
        self.docker.export_metadata.assert_not_called()
        self.docker.stop_owned.assert_called_once()
