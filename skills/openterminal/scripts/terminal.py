#!/usr/bin/env python3
"""On-demand, owned OpenTerminal containers. Python 3.10+, standard library only.

No daemon calls happen at import time. DockerClient's runner, APIClient's connection
factory, and execution clocks are injectable for offline tests. Commands are Linux
shell code sent as JSON; Docker is always called with an argument array, shell=False.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import io
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import secrets
import stat
import subprocess
import sys
import tarfile
import time
from typing import Any, Callable
from urllib.parse import urlencode, quote
import uuid


DEFAULT_IMAGE = "ghcr.io/open-webui/open-terminal:latest"
IMAGE_RE = re.compile(r"ghcr\.io/open-webui/open-terminal(?::(?:latest|slim|alpine)|@sha256:[0-9a-f]{64})\Z")
ID_RE = re.compile(r"[0-9a-f]{64}\Z")
IMAGE_ID_RE = re.compile(r"sha256:[0-9a-f]{64}\Z")
OWNER_KEY = "io.codex.openterminal.owner"
OWNER_VALUE = "openterminal-skill-v1"
RUN_KEY = "io.codex.openterminal.run-id"
WORKSPACE_KEY = "io.codex.openterminal.workspace"
CONTAINER_WORK = "/home/user/work"
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_JOB_BYTES = 1024 * 1024
MAX_HTTP_JSON = 2 * 1024 * 1024
MAX_OUTPUT_BYTES = 4 * 1024 * 1024
MAX_BATCH_OUTPUT_BYTES = 8 * 1024 * 1024


class TerminalError(Exception):
    """An operational failure with a safe, non-secret message."""


def check_image(image: str) -> str:
    if not isinstance(image, str) or not IMAGE_RE.fullmatch(image):
        raise TerminalError("Use the official image with latest/slim/alpine or an explicit sha256 digest.")
    return image


def check_run_id(value: str) -> str:
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        raise TerminalError("run-id must be a canonical UUID.") from None
    if str(parsed) != value:
        raise TerminalError("run-id must be a canonical UUID.")
    return value


def normalize_endpoint(endpoint: str) -> str:
    if not isinstance(endpoint, str) or any(c in endpoint for c in "\r\n\x00"):
        raise TerminalError("Invalid Docker endpoint.")
    for prefix in ("npipe:////./pipe/", "npipe://./pipe/"):
        if endpoint.startswith(prefix):
            suffix = endpoint[len(prefix):]
            if suffix and re.fullmatch(r"[A-Za-z0-9_.-]+", suffix):
                return "npipe:////./pipe/" + suffix
            raise TerminalError("Invalid local Docker named-pipe endpoint.")
    if endpoint.startswith("unix:///"):
        path = endpoint[len("unix://"):]
        if bool(path.strip("/")) and "?" not in path and "#" not in path:
            return endpoint
    raise TerminalError("This helper permits local Unix sockets or local named pipes only; remote Docker is refused.")


def local_endpoint(endpoint: str) -> bool:
    try:
        normalize_endpoint(endpoint)
        return True
    except TerminalError:
        return False


def check_image_id(image_id: str) -> str:
    if not isinstance(image_id, str) or not IMAGE_ID_RE.fullmatch(image_id):
        raise TerminalError("A resolved Docker sha256 image ID is required for container creation.")
    return image_id


def redact(value: Any, secret: str | None = None) -> Any:
    if isinstance(value, str):
        return value.replace(secret, "[REDACTED]") if secret else value
    if isinstance(value, list):
        return [redact(v, secret) for v in value]
    if isinstance(value, dict):
        return {str(k): redact(v, secret) for k, v in value.items()}
    return value


def workspace_path(value: str | Path) -> Path:
    path = Path(value).expanduser().resolve(strict=True)
    if not path.is_dir():
        raise TerminalError("Workspace must be an existing directory.")
    return path


def _reparse(path: Path) -> bool:
    try:
        st = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & 0x400)


def contained_path(workspace: Path, value: str | Path, *, must_exist: bool = False) -> Path:
    if not isinstance(value, (str, Path)) or not str(value) or "\x00" in str(value):
        raise TerminalError("A nonempty workspace file path is required.")
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = workspace / candidate
    candidate = candidate.absolute()
    resolved = candidate.resolve(strict=must_exist)
    try:
        relative = resolved.relative_to(workspace)
    except ValueError:
        raise TerminalError("Host file path escapes the explicit workspace.") from None
    if not relative.parts:
        raise TerminalError("A file path, not the workspace directory, is required.")
    # Reject links/junctions even if they currently resolve inside this workspace.
    current = workspace
    lexical = Path(os.path.normpath(candidate))
    try:
        components = lexical.relative_to(workspace).parts
    except ValueError:
        raise TerminalError("Host path is outside the explicit workspace.") from None
    for component in components:
        if component in (".", "..") or ":" in component or PureWindowsPath(component).is_reserved():
            raise TerminalError("Unsafe or reserved host path component.")
        current = current / component
        if _reparse(current):
            raise TerminalError("Host file paths must not contain symbolic links or junctions.")
    return resolved


def container_path(value: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        raise TerminalError("Container paths must be nonempty relative POSIX paths.")
    parts = value.split("/")
    if value.startswith("/") or any(p in ("", ".", "..") for p in parts):
        raise TerminalError("Container paths must stay beneath /home/user/work without traversal.")
    return CONTAINER_WORK + "/" + str(PurePosixPath(value))


def ownership_labels(workspace: Path, run_id: str) -> dict[str, str]:
    return {OWNER_KEY: OWNER_VALUE, RUN_KEY: check_run_id(run_id),
            WORKSPACE_KEY: hashlib.sha256(os.fsencode(str(workspace))).hexdigest()}


def unique_fields(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise TerminalError("Duplicate JSON field in job or manifest.")
    return values


def load_job(workspace: Path, filename: str | Path) -> dict[str, Any]:
    path = contained_path(workspace, filename, must_exist=True)
    if not path.is_file() or path.stat().st_size > MAX_JOB_BYTES:
        raise TerminalError("Job must be a regular JSON file no larger than 1 MiB.")
    try:
        job = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
    except (ValueError, UnicodeError):
        raise TerminalError("Job is not valid UTF-8 JSON.") from None
    if not isinstance(job, dict) or set(job) - {"commands", "timeout_seconds", "inputs", "exports"}:
        raise TerminalError("Job supports only commands, timeout_seconds, inputs and exports.")
    commands = job.get("commands")
    if not isinstance(commands, list) or not commands or len(commands) > 100:
        raise TerminalError("commands must contain 1..100 shell strings.")
    if any(not isinstance(c, str) or not c.strip() or "\x00" in c for c in commands):
        raise TerminalError("Every command must be a nonempty Linux shell string without NUL.")
    timeout = job.get("timeout_seconds", 120)
    if type(timeout) not in (int, float) or not 1 <= timeout <= 3600:
        raise TerminalError("timeout_seconds must be a finite number from 1 to 3600.")
    normalized: dict[str, Any] = {"commands": commands, "timeout_seconds": float(timeout),
                                  "inputs": [], "exports": []}
    input_paths: set[str] = set()
    export_paths: set[Path] = set()
    for section in ("inputs", "exports"):
        entries = job.get(section, [])
        if not isinstance(entries, list) or len(entries) > 100:
            raise TerminalError(f"{section} must be a list of at most 100 file transfers.")
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"source", "destination"}:
                raise TerminalError(f"Each {section} entry needs exactly source and destination.")
            if section == "inputs":
                source = contained_path(workspace, entry["source"], must_exist=True)
                if not source.is_file() or source.stat().st_size > MAX_FILE_BYTES:
                    raise TerminalError("Inputs must be regular files no larger than 50 MiB each.")
                destination = container_path(entry["destination"])
                if destination in input_paths:
                    raise TerminalError("Two inputs have the same container destination.")
                input_paths.add(destination)
                normalized[section].append({"source": str(source), "destination": destination})
            else:
                source = container_path(entry["source"])
                destination = contained_path(workspace, entry["destination"])
                state_root = workspace / "work" / "openterminal"
                if destination.is_relative_to(state_root):
                    raise TerminalError("Exports cannot overwrite OpenTerminal state directories.")
                if destination.exists() or destination in export_paths:
                    raise TerminalError("Export destination already exists or is duplicated.")
                export_paths.add(destination)
                normalized[section].append({"source": source, "destination": str(destination)})
    return normalized


class DockerClient:
    def __init__(self, *, runner: Callable = subprocess.run, env: dict[str, str] | None = None):
        self.runner = runner
        self.env = dict(os.environ if env is None else env)
        self.context: str | None = None
        self.endpoint: str | None = None
        self.daemon_id: str | None = None
        self.info: dict[str, Any] = {}

    def _call(self, args: list[str], *, timeout: float = 30, check: bool = True,
              secret: str | None = None, input_bytes: bytes | None = None,
              daemon: bool = True) -> subprocess.CompletedProcess:
        env = dict(self.env)
        prefix = ["docker"]
        if daemon:
            if not self.context or not self.endpoint:
                raise TerminalError("Docker context has not been verified.")
            # Pin the verified endpoint itself. A context file can be edited while
            # a job runs; a context name alone would then select another daemon.
            prefix += ["--host", self.endpoint]
            for name in ("DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH"):
                env.pop(name, None)
        if secret is not None:
            env["OPEN_TERMINAL_API_KEY"] = secret
        try:
            result = self.runner(prefix + args, input=input_bytes, capture_output=True,
                                 timeout=timeout, shell=False, env=env)
        except subprocess.TimeoutExpired:
            raise TerminalError(f"Docker {args[0]} exceeded its operation deadline; outcome may be unknown.") from None
        except OSError:
            raise TerminalError("Docker CLI is unavailable or could not be executed.") from None
        if check and result.returncode:
            # Daemon errors can include environment values; never echo raw output.
            raise TerminalError(f"Docker {args[0]} failed with exit status {result.returncode}.")
        return result

    @staticmethod
    def _text(result: subprocess.CompletedProcess) -> str:
        output = result.stdout
        return output.decode("utf-8", "replace").strip() if isinstance(output, bytes) else str(output).strip()

    def _json(self, args: list[str], **kwargs: Any) -> Any:
        try:
            return json.loads(self._text(self._call(args, **kwargs)))
        except (ValueError, TypeError):
            raise TerminalError("Docker returned an unexpected JSON response.") from None

    def discover(self, context: str | None = None, *, expected_endpoint: str | None = None,
                 expected_daemon_id: str | None = None) -> dict[str, Any]:
        if context is None:
            context = self._text(self._call(["context", "show"], daemon=False))
        if not isinstance(context, str) or not context or context.startswith("-") or any(c in context for c in "\r\n\x00"):
            raise TerminalError("Invalid Docker context name.")
        inspected = self._json(["context", "inspect", context], daemon=False)
        try:
            endpoint = inspected[0]["Endpoints"]["docker"]["Host"]
        except (IndexError, KeyError, TypeError):
            raise TerminalError("Docker context has no usable endpoint.") from None
        endpoint = normalize_endpoint(endpoint)
        if expected_endpoint is not None and endpoint != normalize_endpoint(expected_endpoint):
            raise TerminalError("Docker context endpoint changed; refusing container mutation.")
        self.context, self.endpoint = context, endpoint
        info = self._json(["info", "--format", "{{json .}}"])
        if not isinstance(info, dict) or info.get("OSType") != "linux":
            raise TerminalError("A running local Docker daemon in Linux-container mode is required.")
        daemon_id = info.get("ID")
        if not isinstance(daemon_id, str) or not daemon_id:
            raise TerminalError("Docker did not report a daemon identity.")
        if expected_daemon_id is not None and daemon_id != expected_daemon_id:
            raise TerminalError("Docker daemon identity changed; refusing container mutation.")
        self.daemon_id = daemon_id
        self.info = {"context": context, "endpoint": endpoint, "daemon_id": daemon_id,
                     "os_type": info["OSType"], "architecture": info.get("Architecture"),
                     "server_version": info.get("ServerVersion")}
        return dict(self.info)

    def image_info(self, image: str) -> dict[str, Any] | None:
        check_image(image)
        template = '{"id":{{json .Id}},"digests":{{json .RepoDigests}}}'
        result = self._call(["image", "inspect", "--format", template, image], check=False)
        if result.returncode:
            error = result.stderr.decode("utf-8", "replace") if isinstance(result.stderr, bytes) else str(result.stderr)
            if "No such image" in error or "No such object" in error:
                return None
            raise TerminalError("Docker image inspection failed; absence was not established.")
        try:
            data = json.loads(self._text(result))
        except ValueError:
            raise TerminalError("Unexpected Docker image metadata.") from None
        if not isinstance(data, dict) or not isinstance(data.get("id"), str):
            raise TerminalError("Unexpected Docker image metadata.")
        check_image_id(data["id"])
        return {"reference": image, "id": data["id"], "digests": data.get("digests") or []}

    def ensure_image(self, image: str) -> dict[str, Any]:
        result = self.image_info(image)
        if result is None:
            self._call(["pull", check_image(image)], timeout=900)
            result = self.image_info(image)
            if result is None:
                raise TerminalError("Image is unavailable after pull.")
        return result

    def create(self, name: str, labels: dict[str, str], image: str, key: str) -> str:
        args = ["create", "--name", name, "--restart=no", "--init", "--pids-limit", "256",
                "--cpus", "2", "--memory", "2g", "--publish", "127.0.0.1::8000",
                "--env", "OPEN_TERMINAL_API_KEY"]
        for label, value in sorted(labels.items()):
            args += ["--label", f"{label}={value}"]
        args += [check_image_id(image)]
        container_id = self._text(self._call(args, secret=key, timeout=60))
        if not ID_RE.fullmatch(container_id):
            raise TerminalError("Docker create did not return a complete container ID; reconcile its recorded name.")
        return container_id

    def inspect(self, container: str, *, missing_ok: bool = False) -> dict[str, Any] | None:
        # Selected fields only. In particular never request or return Config.Env.
        template = ('{"id":{{json .Id}},"name":{{json .Name}},"labels":{{json .Config.Labels}},'
                    '"state":{{json .State}},"ports":{{json .NetworkSettings.Ports}}}')
        result = self._call(["container", "inspect", "--format", template, container], check=False)
        if result.returncode:
            error = result.stderr.decode("utf-8", "replace") if isinstance(result.stderr, bytes) else str(result.stderr)
            if missing_ok and ("No such object" in error or "No such container" in error):
                return None
            raise TerminalError("Container inspection failed; stopped state is unverified.")
        try:
            data = json.loads(self._text(result))
        except ValueError:
            raise TerminalError("Unexpected container metadata.") from None
        if not isinstance(data, dict) or not ID_RE.fullmatch(str(data.get("id", ""))):
            raise TerminalError("Container inspection did not identify a complete container ID.")
        return data

    def owned(self, container_id: str, labels: dict[str, str]) -> dict[str, Any]:
        if not ID_RE.fullmatch(container_id):
            raise TerminalError("A complete container ID is required.")
        data = self.inspect(container_id)
        if data is None or data.get("id") != container_id or not isinstance(data.get("labels"), dict):
            raise TerminalError("Container identity does not match its ownership record.")
        if any(data["labels"].get(k) != v for k, v in labels.items()):
            raise TerminalError("Container ownership labels do not match; refusing mutation.")
        return data

    def start(self, container_id: str, labels: dict[str, str]) -> int:
        self.owned(container_id, labels)
        self._call(["start", container_id], timeout=60)
        data = self.owned(container_id, labels)
        if not data.get("state", {}).get("Running"):
            raise TerminalError("Owned container did not remain running.")
        ports = data.get("ports", {}).get("8000/tcp")
        if not isinstance(ports, list) or len(ports) != 1 or ports[0].get("HostIp") != "127.0.0.1":
            raise TerminalError("API publication is not an exclusive loopback mapping.")
        try:
            port = int(ports[0]["HostPort"])
        except (ValueError, TypeError, KeyError):
            raise TerminalError("Docker returned an invalid API port.") from None
        if not 1 <= port <= 65535:
            raise TerminalError("Docker returned an invalid API port.")
        return port

    def copy_input(self, container_id: str, labels: dict[str, str], source: Path,
                   destination: str, workspace: Path) -> None:
        source = contained_path(workspace, source, must_exist=True)
        if not source.is_file() or source.stat().st_size > MAX_FILE_BYTES:
            raise TerminalError("Input changed or exceeds the file-size limit.")
        self.owned(container_id, labels)
        # The official image's real user IDs are queried instead of assumed.
        uid = self._text(self._call(["exec", container_id, "id", "-u", "user"]))
        gid = self._text(self._call(["exec", container_id, "id", "-g", "user"]))
        if not uid.isdigit() or not gid.isdigit():
            raise TerminalError("Could not identify the image's work user.")
        relative = destination.removeprefix(CONTAINER_WORK + "/")
        if container_path(relative) != destination:
            raise TerminalError("Input destination escaped the container workspace.")
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as archive:
            parent = PurePosixPath(relative).parent
            directories = list(reversed(parent.parents)) + [parent]
            for directory in directories:
                if str(directory) == ".":
                    continue
                entry = tarfile.TarInfo(str(directory))
                entry.type, entry.mode, entry.uid, entry.gid = tarfile.DIRTYPE, 0o755, int(uid), int(gid)
                archive.addfile(entry)
            entry = tarfile.TarInfo(relative)
            entry.size, entry.mode, entry.uid, entry.gid = source.stat().st_size, 0o644, int(uid), int(gid)
            with source.open("rb") as stream:
                archive.addfile(entry, stream)
        self._call(["cp", "-a", "-", f"{container_id}:{CONTAINER_WORK}/"],
                   input_bytes=buf.getvalue(), timeout=120)

    def export_metadata(self, container_id: str, labels: dict[str, str], source: str) -> dict[str, Any]:
        self.owned(container_id, labels)
        code = ("import pathlib,stat,sys,json,hashlib; p=pathlib.Path(sys.argv[1]); "
                "r=pathlib.Path('/home/user/work'); "
                "assert p.is_absolute() and p!=r and p.resolve().is_relative_to(r.resolve()); "
                "assert not any(q.is_symlink() for q in [p,*p.parents]); "
                "s=p.stat(); assert stat.S_ISREG(s.st_mode) and s.st_size<=52428800; "
                "print(json.dumps({'size':s.st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))")
        data = self._json(["exec", container_id, "python3", "-c", code, source], timeout=30)
        if (not isinstance(data, dict) or type(data.get("size")) is not int
                or not 0 <= data["size"] <= MAX_FILE_BYTES
                or not re.fullmatch(r"[0-9a-f]{64}", str(data.get("sha256", "")))):
            raise TerminalError("Export source is not a verified bounded regular file.")
        return data

    def stop_owned(self, container_id: str, labels: dict[str, str], *, remove: bool = False) -> dict[str, Any]:
        errors: list[str] = []
        stopped = False
        for _ in range(2):
            try:
                data = self.owned(container_id, labels)
                state = data.get("state", {})
                if state.get("Running") or state.get("Restarting"):
                    try:
                        self._call(["stop", "--timeout", "5", container_id], timeout=20)
                    except TerminalError as exc:
                        errors.append(str(exc))
                    data = self.owned(container_id, labels)
                    state = data.get("state", {})
                if state.get("Running") is False and not state.get("Restarting"):
                    stopped = True
                    break
            except TerminalError as exc:
                errors.append(str(exc))
        removed = False
        if stopped and remove:
            try:
                self.owned(container_id, labels)
                self._call(["rm", container_id], timeout=30)
                if self.inspect(container_id, missing_ok=True) is not None:
                    raise TerminalError("Container removal could not be verified.")
                removed = True
            except TerminalError as exc:
                errors.append(str(exc))
        return {"stopped_verified": stopped, "removed_verified": removed, "errors": errors}


class APIClient:
    def __init__(self, port: int, key: str, session_id: str, *,
                 connection_factory: Callable = http.client.HTTPConnection,
                 clock: Callable = time.monotonic):
        if type(port) is not int or not 1 <= port <= 65535:
            raise TerminalError("Invalid loopback API port.")
        self.port, self.key, self.session_id = port, key, session_id
        self.connection_factory, self.clock = connection_factory, clock

    def request(self, method: str, path: str, *, query: dict | None = None,
                payload: dict | None = None, timeout: float = 5,
                limit: int = MAX_HTTP_JSON, raw: bool = False) -> Any:
        if not path.startswith("/") or path.startswith("//") or "?" in path or "\x00" in path:
            raise TerminalError("Invalid API request path.")
        deadline = self.clock() + max(0.05, timeout)
        target = path + ("?" + urlencode(query) if query else "")
        conn = self.connection_factory("127.0.0.1", self.port, timeout=min(3, timeout))
        headers = {"Authorization": "Bearer " + self.key, "X-Session-Id": self.session_id,
                   "X-User-Id": "openterminal-skill", "Accept": "application/json"}
        body = None
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        try:
            conn.request(method, target, body=body, headers=headers)
            remaining = deadline - self.clock()
            if remaining <= 0:
                raise TerminalError("API request exceeded its deadline.")
            if getattr(conn, "sock", None):
                conn.sock.settimeout(remaining)
            response = conn.getresponse()
            if not 200 <= response.status < 300:
                # No redirects and no response bodies in errors: these may carry secrets.
                raise TerminalError(f"API {method} request failed with HTTP {response.status}.")
            length = response.getheader("Content-Length")
            if length is not None and (not length.isdigit() or int(length) > limit):
                raise TerminalError("API response exceeds the configured byte limit.")
            chunks: list[bytes] = []
            size = 0
            while True:
                remaining = deadline - self.clock()
                if remaining <= 0:
                    raise TerminalError("API response exceeded its deadline.")
                if getattr(conn, "sock", None):
                    conn.sock.settimeout(remaining)
                chunk = response.read1(min(65536, limit - size + 1))
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise TerminalError("API response exceeds the configured byte limit.")
                chunks.append(chunk)
            data = b"".join(chunks)
            if raw:
                return data
            try:
                return json.loads(data.decode("utf-8"))
            except (ValueError, UnicodeError):
                raise TerminalError("API returned an invalid JSON response.") from None
        except (OSError, http.client.HTTPException):
            raise TerminalError(f"API {method} transport failed; a submitted command's outcome may be unknown.") from None
        finally:
            conn.close()


def execute_command(api: APIClient, command: str, cwd: str, timeout_seconds: float, *,
                    clock: Callable = time.monotonic, sleep: Callable = time.sleep,
                    on_update: Callable | None = None,
                    output_budget: int = MAX_OUTPUT_BYTES) -> dict[str, Any]:
    if type(output_budget) is not int or not 0 <= output_budget <= MAX_OUTPUT_BYTES:
        raise TerminalError("Execution output budget must be an integer from zero through 4 MiB.")
    deadline = clock() + timeout_seconds
    result: dict[str, Any] = {"command_sha256": hashlib.sha256(command.encode("utf-8")).hexdigest(),
                              "process_id": None, "status": "submitting", "exit_code": None,
                              "output": [], "server_truncated": False, "local_truncated": False,
                              "timed_out": False, "next_offset": 0,
                              "output_budget_bytes_used": 0}
    output_bytes = 0
    process_id: str | None = None

    def update() -> None:
        if on_update:
            on_update(result)

    try:
        update()
        # Exactly one POST. A lost response is reconciled below, never replayed.
        data = api.request("POST", "/execute", query={"wait": 0, "tail": 100},
                           payload={"command": command, "cwd": cwd}, timeout=min(5, timeout_seconds))
        while True:
            if not isinstance(data, dict):
                raise TerminalError("Execution API returned unexpected process metadata.")
            new_id = data.get("id")
            if not isinstance(new_id, str) or not new_id or len(new_id) > 200:
                raise TerminalError("Execution API omitted a usable process identity.")
            if process_id is not None and new_id != process_id:
                raise TerminalError("Execution API process identity changed.")
            process_id, result["process_id"] = new_id, new_id
            offset = data.get("next_offset")
            if type(offset) is not int or offset < result["next_offset"]:
                raise TerminalError("Execution API output offset is invalid or moved backwards.")
            result["next_offset"] = offset
            output = data.get("output")
            if not isinstance(output, list):
                raise TerminalError("Execution API output must be a list of entries.")
            result["server_truncated"] |= bool(data.get("truncated"))
            for entry in output:
                if (not isinstance(entry, dict) or entry.get("type") not in ("output", "stdout", "stderr")
                        or not isinstance(entry.get("data"), str)):
                    raise TerminalError("Execution API returned an invalid output entry.")
                # Reserve pretty-print indentation overhead as well as data bytes.
                encoded = json.dumps(entry, ensure_ascii=False, indent=2).encode("utf-8")
                cost = len(encoded) + 32 * (encoded.count(b"\n") + 1)
                if output_bytes + cost <= output_budget:
                    result["output"].append(entry)
                    output_bytes += cost
                    result["output_budget_bytes_used"] = output_bytes
                else:
                    result["local_truncated"] = True
            status = data.get("status")
            if status not in ("running", "done", "killed"):
                raise TerminalError("Execution API returned an unknown process status.")
            result["status"], result["exit_code"] = status, data.get("exit_code")
            update()
            remaining = deadline - clock()
            if remaining <= 0:
                result["timed_out"] = True
                result["status"] = "deadline_exceeded"
                try:
                    api.request("DELETE", "/execute/" + quote(process_id, safe=""),
                                query={"force": "true"}, timeout=3)
                    result["cancellation"] = "force_requested; full termination requires container stop"
                except TerminalError as exc:
                    result["cancellation_error"] = str(exc)
                update()
                return result
            if status != "running":
                if type(result["exit_code"]) is not int:
                    raise TerminalError("Finished command has no numeric exit code.")
                return result
            # wait is a server wait window, never the execution deadline.
            data = api.request("GET", "/execute/" + quote(process_id, safe="") + "/status",
                               query={"wait": min(1, remaining), "offset": offset, "tail": 100},
                               timeout=min(3, remaining))
            if isinstance(data, dict) and data.get("status") == "running":
                sleep(min(0.05, max(0, deadline - clock())))
    except TerminalError as exc:
        result["error"] = str(exc)
        if process_id is None:
            result["status"] = "submission_outcome_unknown"
            try:
                processes = api.request("GET", "/execute", timeout=3)
                if isinstance(processes, list):
                    result["reconciled_processes"] = [
                        {k: p.get(k) for k in ("id", "status", "exit_code")}
                        for p in processes if isinstance(p, dict)]
            except TerminalError as reconcile_error:
                result["reconciliation_error"] = str(reconcile_error)
        elif clock() >= deadline:
            result["timed_out"], result["status"] = True, "deadline_exceeded"
            try:
                api.request("DELETE", "/execute/" + quote(process_id, safe=""),
                            query={"force": "true"}, timeout=3)
                result["cancellation"] = "force_requested; full termination requires container stop"
            except TerminalError as cancel_error:
                result["cancellation_error"] = str(cancel_error)
        else:
            result["status"] = "execution_observation_failed"
        update()
        return result


def atomic_json(path: Path, data: dict, *, secret: str | None = None) -> None:
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(redact(data, secret), stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return True
    if os.name == "nt":
        # os.kill(pid, 0) is not a safe liveness probe on Windows.
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL
        handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE only
        if not handle:
            # ERROR_INVALID_PARAMETER means no process; denied/unknown stays active.
            return ctypes.get_last_error() != 87
        try:
            return kernel.WaitForSingleObject(handle, 0) != 0  # WAIT_OBJECT_0 = exited
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True


class WorkspaceLock:
    def __init__(self, workspace: Path, run_id: str, *, recover: bool = False):
        self.workspace, self.run_id, self.recover = workspace, run_id, recover
        self.path = contained_path(workspace, "work/openterminal/.lock")
        self.token = uuid.uuid4().hex

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            if not self.recover:
                raise TerminalError("Workspace is locked by another run; inspect its manifest before recovery.") from None
            try:
                previous = json.loads(self.path.read_text(encoding="utf-8"))
                if previous.get("run_id") != self.run_id or _pid_alive(int(previous.get("pid", -1))):
                    raise TerminalError("Workspace lock is active or belongs to a different run.")
                self.path.unlink()
                fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except (OSError, ValueError, TypeError):
                raise TerminalError("Could not safely recover the workspace lock.") from None
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"pid": os.getpid(), "run_id": self.run_id, "token": self.token}, stream)
        return self

    def __exit__(self, *_args):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data.get("token") == self.token:
                self.path.unlink()
        except (OSError, ValueError):
            pass


def wait_ready(api: APIClient, *, clock: Callable = time.monotonic,
               sleep: Callable = time.sleep, seconds: float = 90) -> None:
    deadline = clock() + seconds
    while clock() < deadline:
        try:
            health = api.request("GET", "/health", timeout=min(3, max(0.1, deadline - clock())))
            processes = api.request("GET", "/execute", timeout=min(3, max(0.1, deadline - clock())))
            if health == {"status": "ok"} and isinstance(processes, list):
                return
        except TerminalError:
            pass
        sleep(min(0.5, max(0, deadline - clock())))
    raise TerminalError("OpenTerminal did not become healthy and authenticated within the startup budget.")


def save_export(workspace: Path, destination: str | Path, data: bytes,
                expected: dict[str, Any]) -> dict[str, Any]:
    if len(data) > MAX_FILE_BYTES or len(data) != expected["size"]:
        raise TerminalError("Export byte count differs from the verified source or exceeds 50 MiB.")
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected["sha256"]:
        raise TerminalError("Export changed during transfer; refusing inconsistent output.")
    path = contained_path(workspace, destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    path = contained_path(workspace, path)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        raise TerminalError("Export destination already exists; it was not overwritten.") from None
    return {"destination": str(path), "size": len(data), "sha256": digest}


def run_job(workspace: str | Path, job_file: str | Path, *, image: str = DEFAULT_IMAGE,
            docker: DockerClient | None = None, api_factory: Callable = APIClient,
            clock: Callable = time.monotonic, sleep: Callable = time.sleep,
            run_id: str | None = None) -> tuple[dict[str, Any], int]:
    root = workspace_path(workspace)
    job = load_job(root, job_file)
    check_image(image)
    run_id = check_run_id(run_id) if run_id is not None else str(uuid.uuid4())
    labels = ownership_labels(root, run_id)
    state_dir = contained_path(root, f"work/openterminal/{run_id}")
    docker = docker or DockerClient()
    key = secrets.token_urlsafe(48)
    container_id: str | None = None
    creation_attempted = False
    name = "codex-openterminal-" + run_id
    manifest: dict[str, Any] = {"schema_version": 1, "run_id": run_id, "workspace": str(root),
                                "container_name": name, "container_id": None, "labels": labels,
                                "image_reference": image, "results": [], "exports": [],
                                "status": "preparing", "cleanup": None}
    exit_code = 1
    with WorkspaceLock(root, run_id):
        state_dir.mkdir(parents=False, exist_ok=False)
        manifest_path = state_dir / "manifest.json"

        def persist():
            atomic_json(manifest_path, manifest, secret=key)

        persist()
        try:
            manifest["docker"] = docker.discover()
            persist()
            manifest["image"] = docker.image_info(image)
            if manifest["image"] is None:
                raise TerminalError("Image is not on this computer. Ask the user, then use install to download it.")
            resolved_image_id = check_image_id(manifest["image"]["id"])
            creation_attempted = True
            manifest["status"] = "creating"
            persist()
            container_id = docker.create(name, labels, resolved_image_id, key)
            manifest["container_id"] = container_id
            persist()  # Durable ownership record before start/execution.
            port = docker.start(container_id, labels)
            manifest["api_port"] = port
            manifest["status"] = "starting"
            persist()
            api = api_factory(port, key, run_id)
            wait_ready(api, clock=clock, sleep=sleep)
            api.request("POST", "/files/mkdir", payload={"path": CONTAINER_WORK}, timeout=5)
            for entry in job["inputs"]:
                docker.copy_input(container_id, labels, Path(entry["source"]), entry["destination"], root)
            manifest["status"] = "executing"
            persist()
            for index, command in enumerate(job["commands"]):
                manifest["results"].append({"command_index": index})

                def record(result, index=index):
                    manifest["results"][index] = {"command_index": index, **result}
                    persist()

                result = execute_command(api, command, CONTAINER_WORK, job["timeout_seconds"],
                                         clock=clock, sleep=sleep, on_update=record,
                                         output_budget=min(MAX_OUTPUT_BYTES, max(0, MAX_BATCH_OUTPUT_BYTES - sum(
                                             r.get("output_budget_bytes_used", 0)
                                             for r in manifest["results"][:-1]))))
                if result.get("timed_out"):
                    exit_code = 124
                    manifest["status"] = "command_timed_out"
                    break
                if result.get("error") or result.get("status") != "done" or result.get("exit_code") != 0:
                    exit_code = 1
                    manifest["status"] = "command_failed"
                    break
            else:
                exit_code = 0
                manifest["status"] = "commands_succeeded"
            # After timeout/unknown execution, stop immediately rather than race an export.
            if exit_code == 0:
                for entry in job["exports"]:
                    metadata = docker.export_metadata(container_id, labels, entry["source"])
                    raw = api.request("GET", "/files/view", query={"path": entry["source"], "preview": "false"},
                                      timeout=60, limit=MAX_FILE_BYTES, raw=True)
                    manifest["exports"].append(save_export(root, entry["destination"], raw, metadata))
                    persist()
                manifest["status"] = "succeeded"
        except KeyboardInterrupt:
            manifest["status"], manifest["error"], exit_code = "interrupted", "Interrupted by user.", 130
        except (TerminalError, OSError, ValueError, TypeError) as exc:
            manifest["status"], manifest["error"], exit_code = "failed", str(exc), 1
        finally:
            try:
                saved_docker = manifest.get("docker")
                if creation_attempted and isinstance(saved_docker, dict):
                    docker.discover(saved_docker["context"],
                                    expected_endpoint=saved_docker["endpoint"],
                                    expected_daemon_id=saved_docker["daemon_id"])
                if container_id is None and creation_attempted:
                    candidate = docker.inspect(name, missing_ok=True)
                    if candidate is not None:
                        candidate_id = candidate["id"]
                        docker.owned(candidate_id, labels)
                        container_id = candidate_id
                        manifest["container_id"] = candidate_id
                if container_id is not None:
                    manifest["cleanup"] = docker.stop_owned(container_id, labels)
                    if not manifest["cleanup"]["stopped_verified"] or manifest["cleanup"]["errors"]:
                        exit_code = 1
                else:
                    manifest["cleanup"] = {"stopped_verified": None, "removed_verified": False,
                                           "not_created": True, "errors": []}
            except (TerminalError, OSError, ValueError, TypeError, KeyboardInterrupt) as exc:
                manifest["cleanup"] = {"stopped_verified": False, "removed_verified": False,
                                       "errors": [str(exc) or "Cleanup interrupted; stopped state is unverified."]}
                exit_code = 1
            manifest["helper_exit_code"] = exit_code
            persist()
    return redact(manifest, key), exit_code


def cleanup_run(workspace: str | Path, run_id: str, *, remove: bool = False,
                docker: DockerClient | None = None) -> tuple[dict[str, Any], int]:
    root, run_id = workspace_path(workspace), check_run_id(run_id)
    path = contained_path(root, f"work/openterminal/{run_id}/manifest.json", must_exist=True)
    if path.stat().st_size > 20 * 1024 * 1024:
        raise TerminalError("Manifest exceeds the recovery limit.")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (ValueError, UnicodeError):
        raise TerminalError("Invalid run manifest.") from None
    labels = ownership_labels(root, run_id)
    if (not isinstance(manifest, dict) or manifest.get("run_id") != run_id
            or manifest.get("workspace") != str(root) or manifest.get("labels") != labels):
        raise TerminalError("Run manifest does not match this workspace and run identity.")
    saved_docker = manifest.get("docker")
    if not isinstance(saved_docker, dict) or any(
            not isinstance(saved_docker.get(field), str) or not saved_docker[field].strip()
            for field in ("context", "endpoint", "daemon_id")):
        raise TerminalError("Run has no verified Docker identity for recovery.")
    docker = docker or DockerClient()
    with WorkspaceLock(root, run_id, recover=True):
        docker.discover(saved_docker.get("context"), expected_endpoint=saved_docker.get("endpoint"),
                        expected_daemon_id=saved_docker.get("daemon_id"))
        container_id = manifest.get("container_id")
        if container_id is None:
            expected_name = "codex-openterminal-" + run_id
            if manifest.get("container_name") != expected_name:
                raise TerminalError("Pending container name does not match its run identity.")
            candidate = docker.inspect(expected_name, missing_ok=True)
            if candidate is None:
                manifest["cleanup"] = {"stopped_verified": None, "removed_verified": False,
                                       "not_created": True, "errors": []}
                atomic_json(path, manifest)
                return manifest, 0
            container_id = candidate["id"]
            docker.owned(container_id, labels)
            manifest["container_id"] = container_id
        result = docker.stop_owned(container_id, labels, remove=remove)
        manifest["cleanup"] = result
        atomic_json(path, manifest)
        okay = result["stopped_verified"] and not result["errors"] and (not remove or result["removed_verified"])
        return manifest, 0 if okay else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for command in ("status", "install"):
        child = sub.add_parser(command)
        child.add_argument("--image", default=DEFAULT_IMAGE)
    run = sub.add_parser("run")
    run.add_argument("--workspace", required=True)
    run.add_argument("--job", required=True)
    run.add_argument("--image", default=DEFAULT_IMAGE)
    cleanup = sub.add_parser("cleanup")
    cleanup.add_argument("--workspace", required=True)
    cleanup.add_argument("--run-id", required=True)
    cleanup.add_argument("--remove", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "run":
            result, code = run_job(args.workspace, args.job, image=args.image)
        elif args.action == "cleanup":
            result, code = cleanup_run(args.workspace, args.run_id, remove=args.remove)
        else:
            check_image(args.image)
            docker = DockerClient()
            result = {"docker": docker.discover()}
            result["image"] = docker.ensure_image(args.image) if args.action == "install" else docker.image_info(args.image)
            code = 0
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return code
    except (TerminalError, OSError, ValueError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print(json.dumps({"error": "Interrupted; inspect the run manifest for cleanup status."}), file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
