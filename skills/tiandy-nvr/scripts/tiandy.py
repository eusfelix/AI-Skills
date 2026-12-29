#!/usr/bin/env python3
"""Helper for Tiandy NVRs: look, check health, find and save recordings, events, PTZ.

Reads NVR_HOST, NVR_PORT, NVR_USER and NVR_PASSWORD from the environment, normally
supplied by secrets-vault. Python 3.9+, standard library only. Prints one JSON object.
Commands that change something refuse to run without --approved.
Exit codes: 0 done, 1 something failed, 2 invalid input, 3 login rejected.
"""

import argparse
import base64
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import stat
import struct
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from xml.etree import ElementTree
from xml.sax.saxutils import escape

MAX_IMAGE = 10 * 1024 * 1024
MAX_TEXT = 1024 * 1024
MAX_CHANNEL = 320
AGENT = "tiandy-nvr-helper"
SHOW = ("Paste each markdown line as it is, on its own line in your reply in this conversation. That is the only way "
        "to show it. Send it to another service only if the user asked.")
GIVE = "Give its path in this conversation. Send it to another service only if the user asked."

CACHE = (".ai-skills-cache", "tiandy-nvr")
CACHE_FILES = 500
OWN_IMAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}-ch\d{2,3}-\d{8}T\d{6}Z\.jpg")
OWN_TEMPORARY = re.compile(r"\.tiandy-[A-Za-z0-9_]+\.tmp")
SNAPSHOT = "/CGI/Image/Channels/{}/Shoot"
PORTS = {80: "http", 443: "https", 554: "rtsp", 3000: "tiandy-service",
         3001: "tiandy-data", 8082: "onvif-some-models", 23: "telnet"}


class Failure(Exception):
    """A problem reported by code. The detail never contains credentials."""

    def __init__(self, code, detail="", exit_code=1):
        super().__init__(code)
        self.code, self.detail, self.exit_code = code, detail, exit_code


class Rejected(Failure):
    def __init__(self, detail="Stop here. Repeated wrong logins can lock the account."):
        super().__init__("login-rejected", detail, 3)


# --- authentication -------------------------------------------------------------------

def parse_challenges(headers):
    """Return {scheme: params}, preferring the first digest this helper can compute."""
    found = {}
    for header in headers:
        for match in re.finditer(r'(?i)\b(basic|digest)\b((?:\s*,?\s*[\w-]+\s*=\s*(?:"[^"]*"|[^\s,"]+))*)',
                                 header):
            scheme = match.group(1).lower()
            params = {k.lower(): quoted or plain for k, quoted, plain in
                      re.findall(r'([\w-]+)\s*=\s*(?:"([^"]*)"|([^\s,"]+))', match.group(2))}
            if scheme == "digest":
                algorithm = params.get("algorithm", "MD5").upper()
                if algorithm not in {"MD5", "SHA-256"} or not params.get("nonce"):
                    continue
            found.setdefault(scheme, params)
    return found


class Login:
    """Answers HTTP and RTSP challenges. Sends one attempt per challenge, never a guess."""

    def __init__(self, user, password, basic=True):
        self.user, self._password, self.basic = user, password, basic
        self.scheme, self.params, self.count, self.proven = None, {}, 0, False

    def learn(self, headers):
        found = parse_challenges(headers)
        if not self.basic and "digest" not in found:
            raise Rejected()
        if not headers:
            # Some embedded servers answer 401 without saying how to log in.
            found = {"basic": {}}
        if "digest" in found:
            self.scheme, self.params = "digest", found["digest"]
        elif "basic" in found:
            self.scheme, self.params = "basic", found["basic"]
        else:
            raise Failure("unsupported-login", "The device offers neither Basic nor a known Digest.")
        self.count = 0

    def header(self, method, uri):
        if self.scheme is None:
            return None
        if self.scheme == "basic":
            pair = f"{self.user}:{self._password}".encode("utf-8")
            return "Basic " + base64.b64encode(pair).decode("ascii")
        name = self.params.get("algorithm", "MD5")
        digest = hashlib.sha256 if name.upper() == "SHA-256" else hashlib.md5

        def h(text):
            return digest(text.encode("utf-8")).hexdigest()

        realm, nonce = self.params.get("realm", ""), self.params["nonce"]
        ha1 = h(f"{self.user}:{realm}:{self._password}")
        ha2 = h(f"{method}:{uri}")
        user = self.user.replace("\\", "\\\\").replace('"', '\\"')
        fields = [f'username="{user}"', f'realm="{realm}"', f'nonce="{nonce}"', f'uri="{uri}"']
        qop = [q.strip().lower() for q in self.params.get("qop", "").split(",") if q.strip()]
        if qop:
            if "auth" not in qop:
                raise Failure("unsupported-login", "The device requires a digest mode other than auth.")
            self.count += 1
            nc, cnonce = f"{self.count:08x}", secrets.token_hex(8)
            fields += [f'response="{h(f"{ha1}:{nonce}:{nc}:{cnonce}:auth:{ha2}")}"',
                       "qop=auth", f"nc={nc}", f'cnonce="{cnonce}"']
        else:
            fields.append(f'response="{h(f"{ha1}:{nonce}:{ha2}")}"')
        if "opaque" in self.params:
            fields.append(f'opaque="{self.params["opaque"]}"')
        if "algorithm" in self.params:
            fields.append(f"algorithm={name}")
        return "Digest " + ", ".join(fields)

    def retry(self, sent, headers):
        """Decide whether a 401 deserves one more request, otherwise raise Rejected."""
        stale = any(re.search(r'(?i)stale\s*=\s*"?true', header) for header in headers)
        if sent and not self.proven and not stale:
            raise Rejected()
        self.proven = False
        self.learn(headers)


# --- transport ------------------------------------------------------------------------

class PinnedHTTPS(http.client.HTTPSConnection):
    """HTTPS that checks the certificate fingerprint before any request is sent."""

    def __init__(self, *args, fingerprint, **kwargs):
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        super().__init__(*args, context=context, **kwargs)
        self._fingerprint = fingerprint

    def connect(self):
        super().connect()
        actual = hashlib.sha256(self.sock.getpeercert(True)).hexdigest()
        if not hmac.compare_digest(actual, self._fingerprint):
            self.close()
            raise Failure("certificate-changed", "The certificate does not match --fingerprint.")


def open_http(host, port, timeout, https=False, fingerprint=None):
    if not https:
        return http.client.HTTPConnection(host, port, timeout=timeout)
    if fingerprint:
        return PinnedHTTPS(host, port, timeout=timeout, fingerprint=fingerprint)
    return http.client.HTTPSConnection(host, port, timeout=timeout,
                                       context=ssl.create_default_context())


def read_body(response, limit, deadline):
    chunks, size = [], 0
    while True:
        if time.monotonic() > deadline:
            raise Failure("timeout", "The device did not finish its answer in time.")
        chunk = response.read1(65536)
        if not chunk:
            break
        size += len(chunk)
        if size > limit:
            raise Failure("too-large", f"The answer exceeds {limit} bytes.")
        chunks.append(chunk)
    if response.length:
        raise Failure("truncated", "The connection closed before the whole answer arrived.")
    response.close()  # read1 leaves it open, which would block the next request.
    return b"".join(chunks)


def http_call(connection, login, method, path, limit, timeout, body=None, headers=None):
    """Return status, headers and body. Never follows a redirect."""
    for _ in range(3):
        auth = login.header(method, path) if login else None
        send = {"User-Agent": AGENT, **(headers or {})}
        if auth:
            send["Authorization"] = auth
        try:
            connection.request(method, path, body=body, headers=send)
            response = connection.getresponse()
            data = read_body(response, limit, time.monotonic() + timeout)
        except BaseException:
            connection.close()
            raise
        if response.status != 401 or login is None:
            if auth and response.status < 400:
                login.proven = True
            return response.status, response.headers, data
        login.retry(auth is not None, response.headers.get_all("WWW-Authenticate") or [])
    raise Rejected()


class Rtsp:
    """Just enough RTSP over TCP to check streams and replay recordings."""

    def __init__(self, host, port, login, timeout):
        self.base = f"rtsp://{f'[{host}]' if ':' in host else host}:{port}"
        self.host, self.port, self.login, self.timeout = host, port, login, timeout
        self.sock, self.reader, self.seq = None, None, 0

    def close(self):
        for item in (self.reader, self.sock):
            if item is not None:
                item.close()
        self.sock = self.reader = None

    def connect(self):
        if self.sock is None:
            self.sock = socket.create_connection((self.host, self.port), self.timeout)
            self.reader = self.sock.makefile("rb")

    def send(self, method, url, auth=None, extra=()):
        self.connect()
        self.seq += 1
        lines = [f"{method} {url} RTSP/1.0", f"CSeq: {self.seq}", f"User-Agent: {AGENT}", *extra]
        if auth:
            lines.append(f"Authorization: {auth}")
        self.sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("utf-8"))

    def receive(self, first=b""):
        """Read one RTSP answer. Video packets that arrive before it are skipped."""
        while True:
            start = first or self.reader.read(1)
            first = b""
            if start != b"$":
                break
            header = self.reader.read(3)
            if len(header) < 3:
                raise Failure("bad-answer", "The RTSP session ended early.")
            self.reader.read(int.from_bytes(header[1:], "big"))
        match = re.match(rb"RTSP/\d\.\d (\d{3})", start + self.reader.readline(4096))
        if not match:
            raise Failure("not-rtsp", "The port does not answer as an RTSP server.")
        headers = []
        for _ in range(100):
            line = self.reader.readline(8192).decode("utf-8", "replace").strip()
            if not line:
                break
            name, _, value = line.partition(":")
            headers.append((name.strip().lower(), value.strip()))
        fields = dict(headers)
        length = fields.get("content-length", "0")
        if not length.isdigit() or int(length) > MAX_TEXT:
            raise Failure("bad-answer", "The RTSP answer has an invalid length.")
        body = self.reader.read(int(length))
        fields["www-authenticate"] = [v for name, v in headers if name == "www-authenticate"]
        if fields.get("connection", "").lower() == "close":
            self.close()
        return int(match.group(1)), fields, body

    def call(self, method, path, extra=(), reconnect=True):
        """Return status, headers and body. Path may be a full address on the same device."""
        url = path if path.startswith("rtsp://") else self.base + path
        if method == "DESCRIBE":
            extra = ("Accept: application/sdp", *extra)
        for _ in range(3):
            auth = self.login.header(method, url) if self.login else None
            try:
                try:
                    self.send(method, url, auth, extra)
                    status, fields, body = self.receive()
                except (ConnectionError, Failure):
                    # The device may drop an idle session between requests.
                    if self.seq <= 1 or not reconnect:
                        raise
                    self.close()
                    self.seq = 0
                    self.send(method, url, auth, extra)
                    status, fields, body = self.receive()
            except BaseException:
                self.close()
                raise
            if status != 401 or self.login is None:
                if auth and status < 400:
                    self.login.proven = True
                return status, fields, body
            self.login.retry(auth is not None, fields["www-authenticate"])
        raise Rejected()


def parse_sdp(body):
    tracks, current = [], None
    for line in body.decode("utf-8", "replace").splitlines():
        if line.startswith("m="):
            current = {"kind": line[2:].split(" ")[0][:20]}
            tracks.append(current)
        elif current is not None and line.startswith("a=rtpmap:"):
            current.setdefault("codec", line.partition(" ")[2].split("/")[0][:20])
        elif current is not None and line.startswith("a=framerate:"):
            current["fps"] = line.partition(":")[2].strip()[:10]
    return tracks


# --- validation -----------------------------------------------------------------------

def jpeg_size(data):
    """Return (width, height), or raise if this is not one complete JPEG."""
    if not data.startswith(b"\xff\xd8"):
        raise Failure("not-a-jpeg", "The device answered with something other than a picture.")
    if data.rfind(b"\xff\xd9") < len(data) - 66:
        raise Failure("truncated", "The picture is incomplete.")
    at = 2
    while at + 9 < len(data) and data[at] == 0xFF:
        marker = data[at + 1]
        if marker == 0xFF:
            at += 1
            continue
        length = int.from_bytes(data[at + 2:at + 4], "big")
        if 0xC0 <= marker <= 0xCF and marker not in {0xC4, 0xC8, 0xCC}:
            height = int.from_bytes(data[at + 5:at + 7], "big")
            width = int.from_bytes(data[at + 7:at + 9], "big")
            if width and height:
                return width, height
            break
        if marker == 0xDA or length < 2:
            break
        at += 2 + length
    raise Failure("not-a-jpeg", "The picture has no valid dimensions.")


def channel_list(text):
    found = []
    for part in text.split(","):
        match = re.fullmatch(r"\s*(\d{1,3})(?:-(\d{1,3}))?\s*", part)
        if not match:
            raise argparse.ArgumentTypeError("use numbers such as 1,3,5-8")
        first, last = int(match.group(1)), int(match.group(2) or match.group(1))
        if not 1 <= first <= last <= MAX_CHANNEL:
            raise argparse.ArgumentTypeError(f"channels go from 1 to {MAX_CHANNEL}")
        found += [n for n in range(first, last + 1) if n not in found]
    return found


def port_number(text):
    if not text.isascii() or not text.isdigit() or not 1 <= int(text) <= 65535:
        raise argparse.ArgumentTypeError("a port goes from 1 to 65535")
    return int(text)


def token_text(text):
    if not re.fullmatch(r"[^\x00-\x20<>&\"']{1,128}", text):
        raise argparse.ArgumentTypeError("not a valid token")
    return text


def moment(text):
    try:
        value = datetime.fromisoformat(re.sub(r"[zZ]\Z", "+00:00", text.strip()))
        return value.astimezone(timezone.utc)
    except (ValueError, OverflowError, OSError):
        raise argparse.ArgumentTypeError("use a time such as 2026-01-31T14:00")


def fingerprint(text):
    plain = text.replace(":", "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", plain):
        raise argparse.ArgumentTypeError("expected a SHA-256 certificate fingerprint")
    return plain


def target(args, with_login=True):
    host = os.environ.get("NVR_HOST", "").strip()
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if not re.fullmatch(r"(?!-)[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*", host):
            raise Failure("invalid-host", "NVR_HOST must be a host name or an address, without http://.", 2)
    try:
        port = port_number(os.environ.get("NVR_PORT") or ("443" if args.https else "80"))
    except argparse.ArgumentTypeError as exc:
        raise Failure("invalid-port", f"NVR_PORT: {exc}", 2)
    if not with_login:
        return host, port, None
    user, password = os.environ.get("NVR_USER"), os.environ.get("NVR_PASSWORD")
    if not user or not password:
        raise Failure("missing-login", "NVR_USER and NVR_PASSWORD are required. Run through secrets-vault.", 2)
    if re.search(r"[\x00-\x1f\x7f]", user + password):
        raise Failure("invalid-login", "The user or password contains a control character.", 2)
    if not args.allow_public:
        addresses = {info[4][0].split("%")[0] for info in socket.getaddrinfo(host, None)}
        if any(ipaddress.ip_address(address).is_global for address in addresses):
            raise Failure("public-address", "The NVR is on a public address. Use a VPN, or pass "
                          "--allow-public after the user accepts the exposure.", 2)
    return host, port, Login(user, password)


# --- commands -------------------------------------------------------------------------

def cmd_probe(args):
    host, port, _ = target(args, with_login=False)
    result = {"ports": {}}
    for number in dict.fromkeys([port, args.rtsp_port, *PORTS]):
        label = "configured-http" if number == port and port not in PORTS else PORTS.get(number, "rtsp")
        try:
            socket.create_connection((host, number), min(args.timeout, 3)).close()
            state = "open"
        except ConnectionRefusedError:
            state = "closed"
        except socket.timeout:
            state = "no-answer"
        result["ports"][str(number)] = {"use": label, "state": state}
    if result["ports"][str(port)]["state"] == "open":
        connection = open_http(host, port, args.timeout, args.https, args.fingerprint)
        try:
            status, headers, _ = http_call(connection, None, "GET", "/", MAX_TEXT, args.timeout)
            result["web"] = {"status": status, "server": (headers.get("Server") or "")[:80]}
        except (OSError, http.client.HTTPException, Failure) as exc:
            result["web"] = {"error": describe(exc)[0]}
        finally:
            connection.close()
    tls_port = port if args.https else 443
    if result["ports"][str(tls_port)]["state"] == "open":
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        try:
            with socket.create_connection((host, tls_port), args.timeout) as raw, \
                    context.wrap_socket(raw, server_hostname=host) as tls:
                result["tls_fingerprint"] = hashlib.sha256(tls.getpeercert(True)).hexdigest()
        except OSError as exc:
            result["tls_error"] = describe(exc)[0]
    if result["ports"][str(args.rtsp_port)]["state"] == "open":
        rtsp = Rtsp(host, args.rtsp_port, None, args.timeout)
        try:
            result["rtsp"] = {"status": rtsp.call("OPTIONS", "/")[0]}
        except (OSError, Failure) as exc:
            result["rtsp"] = {"error": describe(exc)[0]}
        finally:
            rtsp.close()
    result["ok"] = any(item["state"] == "open" for item in result["ports"].values())
    return result


def cache_folder(create=False):
    """The one folder this helper cleans. A link is refused, so it cannot lead elsewhere."""
    folder = Path.home()
    for part in CACHE:
        folder = folder / part
        if create:
            folder.mkdir(mode=0o700, exist_ok=True)
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise Failure("unsafe-folder", f"{folder} is not a plain folder.", 2)
    return folder


def clean(folder, hours, dry_run=False, everything=False):
    """Delete expired files made by this helper. Anything else in the folder stays."""
    if not folder.is_dir():
        return {"deleted": 0, "bytes": 0, "remaining": 0}
    now, images, doomed = time.time(), [], []
    for path in folder.iterdir():
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            continue
        age = (now - info.st_mtime) / 3600
        if OWN_IMAGE.fullmatch(path.name):
            images.append((info.st_mtime, info.st_size, path, age))
        elif OWN_TEMPORARY.fullmatch(path.name) and age > 1:
            doomed.append((info.st_size, path))
    images.sort(key=lambda item: item[0], reverse=True)
    kept = 0
    for position, (_, size, path, age) in enumerate(images):
        # The count limit spares the last hour, which may belong to another running task.
        if everything or age > hours or (position >= CACHE_FILES and age > 1):
            doomed.append((size, path))
        else:
            kept += 1
    deleted = freed = 0
    for size, path in doomed:
        try:
            if not dry_run:
                path.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            kept += 1
            continue
        deleted, freed = deleted + 1, freed + size
    return {"would_delete" if dry_run else "deleted": deleted, "bytes": freed, "remaining": kept}


def cmd_cleanup(args):
    folder = cache_folder()
    return {"ok": True, "folder": str(folder), **clean(folder, args.keep_hours, args.dry_run, args.all)}


def save_image(folder, name, data):
    fd, temporary = tempfile.mkstemp(prefix=".tiandy-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(temporary, folder / name)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return folder / name


def each_channel(numbers, action):
    """Run action for every channel, but stop everything when the login is refused."""
    results, code = [], 0
    for position, number in enumerate(numbers):
        entry = {"channel": number}
        try:
            entry.update(action(number))
            entry["ok"] = True
        except (OSError, http.client.HTTPException, Failure) as exc:
            entry["ok"] = False
            entry["error"], entry["detail"] = describe(exc)
            code = 1
            if isinstance(exc, Rejected):
                results.append(entry)
                return {"ok": False, "exit": 3, "channels": results,
                        "not_tried": numbers[position + 1:]}
        results.append(entry)
    return {"ok": not code, "exit": code, "channels": results}


def fetch_image(connection, login, number, timeout):
    status, _, data = http_call(connection, login, "GET", SNAPSHOT.format(number),
                                MAX_IMAGE, timeout, headers={"Accept": "image/jpeg"})
    if status != 200:
        code = {403: "no-permission", 404: "not-found"}.get(status, "http-error")
        if 300 <= status < 400:
            code = "redirected"
        raise Failure(code, f"HTTP {status}")
    return (data, *jpeg_size(data))


def picture_markdown(path, channel):
    """Markdown image with a full path; forward slashes, because Markdown can drop a backslash before a dot."""
    location = str(path)
    if re.match(r"[A-Za-z]:", location):
        location = location.replace("\\", "/")
    return f"![Camera {channel}]({quote(location, safe='/:')})"


def cmd_snapshot(args):
    host, port, login = target(args)
    if args.output_dir:
        folder, cleaned = Path(args.output_dir).expanduser().absolute(), None
        folder.mkdir(parents=True, exist_ok=True)
    else:
        folder = cache_folder(create=True)
        cleaned = clean(folder, args.keep_hours)
    connection = open_http(host, port, args.timeout, args.https, args.fingerprint)
    anonymous = []

    def take(number):
        data, width, height = fetch_image(connection, login, number, args.timeout)
        if login.scheme is None:
            anonymous.append(number)
        now = datetime.now(timezone.utc)
        path = save_image(folder, f"{args.label}-ch{number:02d}-{now:%Y%m%dT%H%M%SZ}.jpg", data)
        return {"file": str(path), "markdown": picture_markdown(path, number), "width": width, "height": height,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(), "taken_utc": now.isoformat(timespec="seconds")}

    try:
        result = each_channel(args.channels, take)
    finally:
        connection.close()
    result["login"], result["delivery"] = login.scheme or "none", SHOW
    if cleaned is None:
        result["kept"] = "until the user deletes them"
    else:
        result["kept"], result["cleaned"] = f"{args.keep_hours} hours", cleaned
    if anonymous:
        result["warning"] = "The NVR served pictures without asking for a login."
    return result


def cmd_streams(args):
    host, _, login = target(args)
    rtsp = Rtsp(host, args.rtsp_port, login, args.timeout)

    def look(number):
        streams = {}
        for index, name in ((1, "main"), (2, "sub")):
            path = f"/{number}/{index}"
            status, _, body = rtsp.call("DESCRIBE", path)
            streams[name] = {"url": rtsp.base + path, "status": status}
            if status == 200:
                streams[name]["tracks"] = parse_sdp(body)
        if not any(s["status"] == 200 for s in streams.values()):
            raise Failure("no-stream", ", ".join(f"{k} {v['status']}" for k, v in streams.items()))
        return {"streams": streams}

    try:
        result = each_channel(args.channels, look)
    finally:
        rtsp.close()
    result["login"] = login.scheme or "none"
    return result


SOAP = ('<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" '
        'xmlns:a="http://www.w3.org/2005/08/addressing"><s:Header>{}</s:Header><s:Body>{}</s:Body></s:Envelope>')
BASE = "http://www.onvif.org/"
DEVICE = BASE + "ver10/device/wsdl"
MEDIA = BASE + "ver10/media/wsdl"
MEDIA2 = BASE + "ver20/media/wsdl"
EVENTS = BASE + "ver10/events/wsdl"
PTZ = BASE + "ver20/ptz/wsdl"
SEARCH = BASE + "ver10/search/wsdl"
REPLAY = BASE + "ver10/replay/wsdl"
SCHEMA = BASE + "ver10/schema"
NOTIFY = "http://docs.oasis-open.org/wsn/b-2"
WSSE = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-"
SERVICES = {MEDIA: "media", MEDIA2: "media2", EVENTS: "events", PTZ: "ptz",
            SEARCH: "search", REPLAY: "replay"}
# ONVIF lets a device answer these before checking the login.
OPEN_CALLS = {"GetSystemDateAndTime", "GetServices", "GetCapabilities"}


def local(element):
    return element.tag.rpartition("}")[2]


def find(element, *names):
    """Walk down by local names, ignoring vendor namespace prefixes."""
    for name in names:
        if element is None:
            return None
        element = next((item for item in element.iter() if local(item) == name), None)
    return element


def find_all(element, name):
    return [item for item in element.iter() if local(item) == name]


def text_of(element, *names):
    item = find(element, *names) if element is not None else None
    return (item.text or "").strip()[:300] if item is not None else None


def parse_time(text):
    """ONVIF dates are UTC. Some devices leave out the Z or send many decimals."""
    match = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d+)?(Z|[+-]\d\d:\d\d)?", (text or "").strip())
    if not match:
        return None
    try:
        value = datetime.fromisoformat(match.group(1) + (match.group(3) or "+00:00").replace("Z", "+00:00"))
        return value.astimezone(timezone.utc) + timedelta(seconds=float(match.group(2) or 0))
    except (ValueError, OverflowError):
        return None


def stamp(value):
    return f"{value.astimezone(timezone.utc):%Y-%m-%dT%H:%M:%SZ}" if value else None


class Onvif:
    def __init__(self, args):
        self.host, port, login = target(args)
        self._password = os.environ["NVR_PASSWORD"]
        # The request is already signed, so a password in clear text is never needed.
        self.login, self.timeout = Login(login.user, self._password, basic=False), args.timeout
        self.proven, self.offset, self.places = False, 0.0, {}
        ports = [args.onvif_port] if args.onvif_port else list(dict.fromkeys(
            ([] if args.https else [port]) + [80, 8082]))
        tried = {}
        for self.port in ports:
            try:
                self.clock = self.post(self.port, "/onvif/device_service",
                                       f'<GetSystemDateAndTime xmlns="{DEVICE}"/>', signed=False)
                break
            except (OSError, http.client.HTTPException, Failure) as exc:
                tried[str(self.port)] = describe(exc)[0]
        else:
            raise Failure("no-onvif", "No ONVIF service answered: " +
                          ", ".join(f"{k} {v}" for k, v in tried.items()))
        utc = find(self.clock, "UTCDateTime")
        try:
            device = datetime(*(int(text_of(utc, part)) for part in
                                ("Year", "Month", "Day", "Hour", "Minute", "Second")), tzinfo=timezone.utc)
            self.offset = device.timestamp() - time.time()
            self.clock_error = round(self.offset)
        except (TypeError, ValueError):
            self.clock_error = None

    def security(self):
        created = stamp(datetime.fromtimestamp(time.time() + self.offset, timezone.utc))
        nonce = secrets.token_bytes(16)
        digest = hashlib.sha1(nonce + created.encode() + self._password.encode("utf-8")).digest()
        return (f'<w:Security s:mustUnderstand="1" xmlns:w="{WSSE}wssecurity-secext-1.0.xsd" '
                f'xmlns:u="{WSSE}wssecurity-utility-1.0.xsd"><w:UsernameToken>'
                f'<w:Username>{escape(self.login.user)}</w:Username><w:Password Type="{WSSE}'
                f'username-token-profile-1.0#PasswordDigest">{base64.b64encode(digest).decode()}</w:Password>'
                f'<w:Nonce EncodingType="{WSSE}soap-message-security-1.0#Base64Binary">'
                f'{base64.b64encode(nonce).decode()}</w:Nonce><u:Created>{created}</u:Created>'
                f'</w:UsernameToken></w:Security>')

    def post(self, port, path, body, signed=True, header="", action=None):
        name, space = re.match(r'<(?:\w+:)?(\w+) xmlns(?::\w+)?="([^"]+)"', body).groups()
        envelope = SOAP.format(header + (self.security() if signed else ""), body).encode("utf-8")
        connection = http.client.HTTPConnection(self.host, port, timeout=self.timeout)
        kind = f'application/soap+xml; charset=utf-8; action="{action or space + "/" + name}"'
        try:
            status, _, data = http_call(connection, self.login if signed else None, "POST", path,
                                        MAX_TEXT, self.timeout, envelope, {"Content-Type": kind})
        finally:
            connection.close()
        if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
            raise Failure("bad-answer", "The ONVIF answer contains a document type.")
        try:
            root = ElementTree.fromstring(data)
        except ElementTree.ParseError:
            raise Failure("not-onvif", f"HTTP {status} without a valid SOAP answer.")
        if local(root) != "Envelope":
            raise Failure("not-onvif", f"HTTP {status} without a SOAP envelope.")
        fault = find(root, "Fault")
        if fault is not None:
            words = " ".join(" ".join(filter(None, (item.text for item in fault.iter()))).split())
            if re.search(r"(?i)not\s*authorized|FailedAuthentication", words):
                if self.proven:
                    raise Failure("no-permission", f"This user may not call {name}.")
                raise Rejected("ONVIF refused the login. It may need its own user. Do not retry.")
            if re.search(r"(?i)ActionNotSupported|not\s*(?:supported|implemented)", words):
                raise Failure("not-supported", f"The recorder does not offer {name}.")
            raise Failure("onvif-fault", words[:200])
        if status != 200:
            raise Failure("http-error", f"HTTP {status}")
        if signed and name not in OPEN_CALLS:
            self.proven = True
        return root

    def device(self, body):
        return self.post(self.port, "/onvif/device_service", body)

    def verify(self):
        """Prove the login with a harmless call, so a later refusal means a missing right."""
        if not self.proven:
            self.info = self.device(f'<GetDeviceInformation xmlns="{DEVICE}"/>')
        return self.info

    def place(self, address, fallback=None):
        """Keep only port and path. The login never goes to another host."""
        parts = urlsplit(address or "")
        try:
            port = parts.port or self.port
        except ValueError:
            port = self.port
        path = (parts.path or fallback or "") + (f"?{parts.query}" if parts.query else "")
        if not re.fullmatch(r"/[\x21-\x7e]*", path):
            raise Failure("bad-answer", "The device announced an invalid service address.")
        return port, path

    def services(self):
        if self.places:
            return self.places
        try:
            answer = self.device(f'<GetServices xmlns="{DEVICE}"><IncludeCapability>false'
                                 '</IncludeCapability></GetServices>')
            for item in find_all(answer, "Service"):
                name = SERVICES.get(text_of(item, "Namespace"))
                if name:
                    self.places[name] = self.place(text_of(item, "XAddr"))
        except Rejected:
            raise
        except Failure:
            pass
        if not self.places:
            answer = self.device(f'<GetCapabilities xmlns="{DEVICE}"><Category>All</Category></GetCapabilities>')
            for tag in ("Media", "Events", "PTZ", "Search", "Replay"):
                address = text_of(find(answer, "Capabilities"), tag, "XAddr")
                if address:
                    self.places[tag.lower()] = self.place(address)
        return self.places

    def call(self, service, body):
        found = self.services().get(service)
        if not found:
            hint = " It needs ONVIF Profile G." if service in {"search", "replay"} else ""
            raise Failure("not-supported", f"The recorder does not announce the ONVIF {service} service.{hint}")
        self.verify()
        return self.post(*found, body)


def cmd_onvif(args):
    client = Onvif(args)
    result = {"ok": True, "port": client.port, "clock_offset_seconds": client.clock_error}
    info = client.verify()
    result["device"] = {key: text_of(info, tag) for key, tag in
                        (("manufacturer", "Manufacturer"), ("model", "Model"), ("firmware", "FirmwareVersion"))}
    result["services"] = sorted(client.services())
    result["can"] = {"live": bool({"media", "media2"} & set(result["services"])),
                     "events": "events" in result["services"], "ptz": "ptz" in result["services"],
                     "recordings": {"search", "replay"} <= set(result["services"])}
    second, answer = "media2" in client.services(), None
    if second:
        try:
            answer = client.call("media2", f'<GetProfiles xmlns="{MEDIA2}"><Type>All</Type></GetProfiles>')
        except Rejected:
            raise
        except Failure:
            second = False
    if answer is None:
        answer = client.call("media", f'<GetProfiles xmlns="{MEDIA}"/>')
    items = find_all(answer, "Profiles")
    result["profiles"] = []
    for item in items[:args.max_profiles]:
        token = item.get("token", "")
        encoder = find(item, "VideoEncoder" if second else "VideoEncoderConfiguration")
        entry = {"token": token[:128], "name": text_of(item, "Name"), "codec": text_of(encoder, "Encoding"),
                 "width": text_of(encoder, "Resolution", "Width"),
                 "height": text_of(encoder, "Resolution", "Height"),
                 "ptz": find(item, "PTZ" if second else "PTZConfiguration") is not None}
        try:
            if second:
                uri = client.call("media2", f'<GetStreamUri xmlns="{MEDIA2}"><Protocol>RTSP</Protocol>'
                                  f'<ProfileToken>{escape(token)}</ProfileToken></GetStreamUri>')
            else:
                uri = client.call("media", f'<GetStreamUri xmlns="{MEDIA}">{stream_setup()}'
                                  f'<ProfileToken>{escape(token)}</ProfileToken></GetStreamUri>')
            entry["url"] = re.sub(r"(?<=://)[^/@]*@", "", text_of(uri, "Uri") or "") or None
        except Rejected:
            raise
        except (OSError, http.client.HTTPException, Failure) as exc:
            entry["error"] = describe(exc)[0]
            result["ok"] = False
        result["profiles"].append(entry)
    if len(items) > args.max_profiles:
        result["profiles_not_shown"] = len(items) - args.max_profiles
    return result


def stream_setup(protocol="RTSP"):
    return (f'<StreamSetup><Stream xmlns="{SCHEMA}">RTP-Unicast</Stream>'
            f'<Transport xmlns="{SCHEMA}"><Protocol>{protocol}</Protocol></Transport></StreamSetup>')


def cmd_health(args):
    host, port, login = target(args)
    result = {"problems": []}
    connection = open_http(host, port, args.timeout, args.https, args.fingerprint)
    first = {}

    def picture(number):
        data, width, height = fetch_image(connection, login, number, args.timeout)
        first[number] = hashlib.sha256(data).digest()
        return {"width": width, "height": height}

    def finish(found, kind):
        for entry in found["channels"]:
            if not entry["ok"]:
                result["problems"].append({"channel": entry["channel"], "check": kind, "error": entry["error"]})
        if found["exit"] == 3:
            result.update(ok=False, exit=3)
        return found["exit"] == 3

    try:
        pictures = each_channel(args.channels, picture)
        result["pictures_ok"] = len(first)
        if finish(pictures, "picture"):
            return result
        if first and args.gap:
            time.sleep(args.gap)
            again = dict(first)

            def compare(number):
                data = fetch_image(connection, login, number, args.timeout)[0]
                if hashlib.sha256(data).digest() == again[number]:
                    raise Failure("same-picture")
                return {}
            # A static scene can repeat too, but real sensors add noise to every picture.
            if finish(each_channel(list(first), compare), "frozen"):
                return result
    finally:
        connection.close()
    rtsp = Rtsp(host, args.rtsp_port, Login(login.user, os.environ["NVR_PASSWORD"]), args.timeout)

    def stream(number):
        status = rtsp.call("DESCRIBE", f"/{number}/1")[0]
        if status != 200:
            raise Failure("no-stream", f"RTSP {status}")
        return {}
    try:
        streams = each_channel(args.channels, stream)
        result["streams_ok"] = sum(entry["ok"] for entry in streams["channels"])
        if finish(streams, "stream"):
            return result
    finally:
        rtsp.close()
    if not args.no_onvif:
        try:
            result["clock_offset_seconds"] = Onvif(args).clock_error
            if abs(result["clock_offset_seconds"] or 0) > args.max_clock_error:
                result["problems"].append({"check": "clock", "error": "wrong-time"})
        except (OSError, http.client.HTTPException, Failure) as exc:
            # Many recorders have ONVIF turned off. That is not a fault of the recorder.
            result["clock_offset_seconds"], result["clock_check"] = None, describe(exc)[0]
    result["checked"] = len(args.channels)
    result["ok"] = not result["problems"]
    return result


# --- recordings -----------------------------------------------------------------------

def search(client, start_body, result_name, item_name, limit):
    """Run one ONVIF search job to its end and always release it."""
    token = text_of(client.call("search", start_body), "SearchToken")
    if not token:
        raise Failure("bad-answer", "The recorder did not start the search.")
    items, complete, deadline = [], False, time.monotonic() + max(60, client.timeout * 2)
    quoted = f"<SearchToken>{escape(token)}</SearchToken>"
    try:
        while time.monotonic() < deadline and len(items) < limit:
            answer = client.call("search", f'<{result_name} xmlns="{SEARCH}">{quoted}<MinResults>1</MinResults>'
                                 f'<MaxResults>100</MaxResults><WaitTime>PT5S</WaitTime></{result_name}>')
            found = find_all(answer, item_name)
            items += found
            if (text_of(answer, "SearchState") or "").lower() == "completed":
                complete = True
                break
            if not found:
                time.sleep(0.3)
    finally:
        try:
            client.call("search", f'<EndSearch xmlns="{SEARCH}">{quoted}</EndSearch>')
        except (OSError, http.client.HTTPException, Failure):
            pass  # The job ends by itself after its keep-alive time.
    return items[:limit], complete and len(items) <= limit


def list_recordings(client):
    items, complete = search(client, f'<FindRecordings xmlns="{SEARCH}"><Scope/><KeepAliveTime>PT60S'
                             '</KeepAliveTime></FindRecordings>', "GetRecordingSearchResults",
                             "RecordingInformation", 1000)
    found = []
    for item in items:
        tracks = [track for track in find_all(item, "Track") if text_of(track, "TrackType") == "Video"]
        found.append({"token": text_of(item, "RecordingToken"), "name": text_of(item, "Source", "Name"),
                      "description": text_of(item, "Source", "Description"),
                      "from": stamp(parse_time(text_of(item, "EarliestRecording"))),
                      "to": stamp(parse_time(text_of(item, "LatestRecording"))),
                      "status": text_of(item, "RecordingStatus"),
                      "video_tracks": [text_of(track, "TrackToken") for track in tracks]})
    return found, complete


def timeline(client, recording, start, end):
    """Turn the recorder's data-present changes into covered intervals and gaps."""
    topic = "http://www.onvif.org/ver10/tev/topicExpression/ConcreteSet"
    items, complete = search(client, (
        f'<FindEvents xmlns="{SEARCH}"><StartPoint>{stamp(start)}</StartPoint><EndPoint>{stamp(end)}</EndPoint>'
        f'<Scope><IncludedRecordings xmlns="{SCHEMA}">{escape(recording["token"])}</IncludedRecordings></Scope>'
        f'<SearchFilter><TopicExpression xmlns="{NOTIFY}" xmlns:tns1="http://www.onvif.org/ver10/topics" '
        f'Dialect="{topic}">tns1:RecordingHistory/Track/State</TopicExpression></SearchFilter>'
        '<IncludeStartState>true</IncludeStartState><KeepAliveTime>PT60S</KeepAliveTime></FindEvents>'),
        "GetEventSearchResults", "Result", 20000)
    changes = []
    for item in items:
        track, when = text_of(item, "TrackToken"), parse_time(text_of(item, "Time"))
        value = next((x.get("Value") for x in find_all(item, "SimpleItem") if x.get("Name") == "IsDataPresent"), None)
        if when is None or value is None or text_of(item, "RecordingToken") != recording["token"]:
            continue
        if recording["video_tracks"] and track and track not in recording["video_tracks"]:
            continue
        changes.append((when, value.lower() in {"true", "1"}))
    if not changes:
        return {"covered": None, "note": "The recorder gave no history for this interval, so gaps are unknown.",
                "complete": complete}
    covered, since = [], None
    for when, present in sorted(changes, key=lambda change: change[0]):
        when = min(max(when, start), end)
        if present and since is None:
            since = when
        elif not present and since is not None:
            covered.append((since, when))
            since = None
    if since is not None:
        latest = parse_time(recording["to"])
        covered.append((since, min(end, latest) if latest and latest > since else end))
    covered = [(a, b) for a, b in covered if b > a]
    gaps, cursor = [], start
    for a, b in covered:
        if a > cursor:
            gaps.append((cursor, a))
        cursor = max(cursor, b)
    if cursor < end:
        gaps.append((cursor, end))

    def show(pairs):
        return [{"from": stamp(a), "to": stamp(b), "seconds": round((b - a).total_seconds())} for a, b in pairs]
    return {"covered": show(covered), "gaps": show(gaps), "complete": complete,
            "covered_percent": round(100 * sum((b - a).total_seconds() for a, b in covered)
                                     / (end - start).total_seconds(), 1)}


def clock_note(client, result):
    result["clock_offset_seconds"] = client.clock_error
    if client.clock_error is None or abs(client.clock_error) > 5:
        result["clock_warning"] = ("Times are the recorder's own. Its clock is off or unknown now, "
                                   "so shift the interval to match real time.")


def cmd_recordings(args):
    if bool(args.start) != bool(args.end):
        raise Failure("invalid-interval", "Give both --from and --to.", 2)
    client = Onvif(args)
    found, complete = list_recordings(client)
    if args.recording:
        found = [item for item in found if item["token"] == args.recording]
        if not found:
            raise Failure("not-found", "The recorder has no recording with that token.")
    result = {"ok": complete, "complete": complete, "recordings": found}
    clock_note(client, result)
    if args.start:
        result["interval"] = {"from": stamp(args.start), "to": stamp(args.end)}
        for item in found:
            try:
                item["timeline"] = timeline(client, item, args.start, args.end)
                if not item["timeline"]["complete"]:
                    result["ok"] = False
            except Rejected:
                raise
            except (OSError, http.client.HTTPException, Failure) as exc:
                item["timeline"] = {"error": describe(exc)[0]}
                result["ok"] = False
    return result


def crc32_mpeg(data):
    crc = 0xFFFFFFFF
    for byte in data:
        crc ^= byte << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7 if crc & 0x80000000 else crc << 1) & 0xFFFFFFFF
    return crc


class TsWriter:
    """Minimal MPEG transport stream with one video track, playable without conversion."""

    PMT, VIDEO = 0x1000, 0x0100

    def __init__(self, handle, codec):
        self.handle, self.codec, self.counters, self.size = handle, codec, {}, 0

        def table(table_id, number, body):
            section = struct.pack(">BHHBBB", table_id, 0xB000 | (len(body) + 9), number, 0xC1, 0, 0) + body
            return b"\0" + section + struct.pack(">I", crc32_mpeg(section))
        kind = 0x24 if codec == "H265" else 0x1B
        self.tables = [(0, table(0, 1, struct.pack(">HH", 1, 0xE000 | self.PMT))),
                       (self.PMT, table(2, 1, struct.pack(">HHBHH", 0xE000 | self.VIDEO, 0xF000, kind,
                                                          0xE000 | self.VIDEO, 0xF000)))]

    def packets(self, pid, payload, pcr=None, key=False):
        first, out = True, []
        while payload or first:
            extra = b""
            if first and pcr is not None:
                extra = bytes([0x50 if key else 0x10]) + struct.pack(">IH", pcr >> 1, (pcr & 1) << 15 | 0x7E00)
            room = 184 - (len(extra) + 1 if extra else 0)
            chunk, payload = payload[:room], payload[room:]
            if len(chunk) < room:
                if not extra:
                    missing = 184 - len(chunk)
                    extra = b"" if missing == 1 else b"\0" + b"\xff" * (missing - 2)
                else:
                    extra += b"\xff" * (room - len(chunk))
                field = bytes([len(extra)]) + extra
            else:
                field = bytes([len(extra)]) + extra if extra else b""
            count = self.counters.get(pid, 0)
            self.counters[pid] = (count + 1) & 15
            out.append(struct.pack(">BHB", 0x47, (0x4000 if first else 0) | pid,
                                   (0x30 if field else 0x10) | count) + field + chunk)
            first = False
        data = b"".join(out)
        self.size += len(data)
        self.handle.write(data)

    def write(self, units, pts, key):
        if key:
            for pid, table in self.tables:
                self.packets(pid, table + b"\xff" * (184 - len(table)))
        clock = pts + 90000
        delimiter = b"\x46\x01\x50" if self.codec == "H265" else b"\x09\xf0"
        kinds = {nal_kind(self.codec, unit) for unit in units}
        if (35 if self.codec == "H265" else 9) not in kinds:
            units = [delimiter, *units]
        stream = b"".join(b"\0\0\0\1" + unit for unit in units)
        encoded = struct.pack(">BHH", 0x21 | (clock >> 29) & 0x0E, (clock >> 14) & 0xFFFE | 1,
                              (clock << 1) & 0xFFFE | 1)
        self.packets(self.VIDEO, b"\0\0\1\xe0\0\0\x84\x80\x05" + encoded + stream,
                     (clock - 45000) & 0x1FFFFFFFF, key)


def nal_kind(codec, unit):
    return (unit[0] >> 1) & 0x3F if codec == "H265" else unit[0] & 0x1F


class Depacketizer:
    """Join RTP payloads into complete H.264 or H.265 units."""

    def __init__(self, codec):
        self.codec, self.partial, self.damaged = codec, None, 0

    def feed(self, payload):
        head = 2 if self.codec == "H265" else 1
        if len(payload) <= head:
            return []
        kind = nal_kind(self.codec, payload)
        group, piece = (48, 49) if self.codec == "H265" else (24, 28)
        if kind == piece:
            flags, data = payload[head], payload[head + 1:]
            if flags & 0x80:
                if self.codec == "H265":
                    begin = bytes([payload[0] & 0x81 | (flags & 0x3F) << 1, payload[1]])
                else:
                    begin = bytes([payload[0] & 0xE0 | flags & 0x1F])
                self.partial = [begin, data]
            elif self.partial is None:
                self.damaged += 1
                return []
            else:
                self.partial.append(data)
            if flags & 0x40:
                unit, self.partial = b"".join(self.partial), None
                return [unit]
            return []
        if self.partial is not None:
            self.partial, self.damaged = None, self.damaged + 1
        if kind == group:
            units, at = [], head
            while at + 2 < len(payload):
                size = int.from_bytes(payload[at:at + 2], "big")
                unit = payload[at + 2:at + 2 + size]
                if size < head or len(unit) < size:
                    self.damaged += 1
                    break
                units.append(unit)
                at += 2 + size
            return units
        if kind > group:
            self.damaged += 1
            return []
        return [payload]


def parse_rtp(packet):
    """Return payload type, marker, sequence, timestamp, recorder time, last flag, payload."""
    if len(packet) < 12 or packet[0] >> 6 != 2:
        return None
    at, when, last = 12 + 4 * (packet[0] & 15), None, False
    if packet[0] & 0x10:
        if len(packet) < at + 4:
            return None
        profile, words = struct.unpack_from(">HH", packet, at)
        body = packet[at + 4:at + 4 + 4 * words]
        if profile in {0xABAC, 0xABAD} and len(body) >= 9:
            seconds, fraction = struct.unpack_from(">II", body)
            when, last = seconds - 2208988800 + fraction / 2 ** 32, bool(body[8] & 0x10)
        at += 4 + 4 * words
    end = len(packet) - (packet[-1] if packet[0] & 0x20 else 0)
    sequence, clock = struct.unpack_from(">HI", packet, 2)
    return packet[1] & 127, bool(packet[1] & 128), sequence, clock, when, last, packet[at:end]


def video_track(body, base):
    """Pick the first supported video track from the session description."""
    track = None
    for line in body.decode("utf-8", "replace").splitlines() + ["m=end"]:
        line = line.strip()
        if line.startswith("m="):
            if track and track.get("codec"):
                break
            parts = line.split(" ")
            track = {"type": int(parts[3])} if parts[0] == "m=video" and len(parts) > 3 and parts[3].isdigit() else None
        elif track is not None and line.startswith("a=rtpmap:"):
            number, _, codec = line[9:].partition(" ")
            name = codec.split("/")[0].upper()
            if number == str(track["type"]) and name in {"H264", "H265", "HEVC"}:
                track["codec"] = "H264" if name == "H264" else "H265"
        elif track is not None and line.startswith("a=control:"):
            track["control"] = line[10:]
        elif track is not None and line.startswith("a=fmtp:"):
            track["sets"] = []
            for text in re.findall(r"sprop-(?:parameter-sets|vps|sps|pps)=([^;\s]+)", line):
                for part in text.split(","):
                    try:
                        track["sets"].append(base64.b64decode(part + "=" * (-len(part) % 4)))
                    except ValueError:
                        pass
    if not track or not track.get("codec"):
        raise Failure("unsupported-video", "The recording is neither H.264 nor H.265.")
    control = track.get("control", "*")
    if control.startswith("rtsp://"):
        parts = urlsplit(control)
        root = urlsplit(base)
        control = f"rtsp://{root.netloc}{parts.path}" + (f"?{parts.query}" if parts.query else "")
    elif control in {"*", ""}:
        control = base
    else:
        control = base.rstrip("/") + "/" + control.lstrip("/")
    track["control"] = control
    return track


def replay(rtsp, url, start, end, save, limit_bytes, deadline):
    """Fetch the interval as fast as the recorder allows. Returns what was really received."""
    status, _, body = rtsp.call("DESCRIBE", url)
    if status != 200:
        raise Failure("no-stream", f"RTSP {status} for the recording")
    track = video_track(body, url)
    need = "Require: onvif-replay"
    status, fields, _ = rtsp.call("SETUP", track["control"],
                                  ("Transport: RTP/AVP/TCP;unicast;interleaved=0-1", need), reconnect=False)
    if status != 200:
        raise Failure("not-supported" if status in {461, 551} else "no-stream", f"RTSP {status} for SETUP")
    session, _, options = fields.get("session", "").partition(";")
    if not re.fullmatch(r"[\x21-\x7e]{1,200}", session):
        raise Failure("bad-answer", "The RTSP session has no identifier.")
    match = re.search(r"interleaved=(\d+)", fields.get("transport", ""))
    channel = int(match.group(1)) if match else 0
    match = re.search(r"timeout=(\d+)", options)
    renew = max(5, min(int(match.group(1)) if match else 60, 60) // 2)
    keep = f"Session: {session}"
    status, _, _ = rtsp.call("PLAY", url, (
        keep, need, "Rate-Control: no",
        f"Range: clock={start:%Y%m%dT%H%M%SZ}-{end:%Y%m%dT%H%M%SZ}"), reconnect=False)
    if status != 200:
        code = {457: "no-footage", 404: "no-footage", 551: "not-supported"}.get(status, "no-stream")
        raise Failure(code, f"RTSP {status} for PLAY")

    writer, joiner = TsWriter(save, track["codec"]), Depacketizer(track["codec"])
    state = {"frames": 0, "lost": 0, "gaps": [], "reason": "end-of-stream", "first": None, "last": None,
             "codec": track["codec"], "timed": True}
    keys = set(range(16, 22)) if track["codec"] == "H265" else {5}
    sets = {32, 33, 34} if track["codec"] == "H265" else {7, 8}
    units, unit_time, unit_clock = [], None, None
    sequence = previous_clock = previous_time = None
    pts, renewed, finished = 0, time.monotonic(), False

    def flush():
        """Write one picture. Returns False when the wanted interval is over."""
        nonlocal units, pts, previous_clock, previous_time
        if not units:
            return True
        kinds = {nal_kind(track["codec"], unit) for unit in units}
        key, picture = bool(kinds & keys), units
        units = []
        if state["first"] is None and not state["frames"]:
            if not key:
                return True
            if not kinds & sets:
                picture = track.get("sets", []) + picture
        when = unit_time
        if when is not None and when > end.timestamp():
            return False
        if state["frames"]:
            step = ((unit_clock - previous_clock) & 0xFFFFFFFF)
            step = step - 2 ** 32 if step >= 2 ** 31 else step
            if when is not None and previous_time is not None:
                step = round((when - previous_time) * 90000)
            if step > 2 * 90000:
                a = previous_time if previous_time is not None else None
                state["gaps"].append({"after": stamp(datetime.fromtimestamp(a, timezone.utc)) if a else None,
                                      "seconds": round(step / 90000)})
                step = 3600
            pts += step if step > 0 else 1
        previous_clock, previous_time = unit_clock, when
        if when is None:
            state["timed"] = False
        else:
            state["first"] = when if state["first"] is None else state["first"]
            state["last"] = when
        state["frames"] += 1
        writer.write(picture, pts, key)
        return True

    try:
        while not finished:
            if time.monotonic() > deadline:
                state["reason"] = "time-limit"
                break
            if writer.size > limit_bytes:
                state["reason"] = "size-limit"
                break
            if time.monotonic() - renewed > renew:
                rtsp.send("OPTIONS", url, rtsp.login.header("OPTIONS", url), (keep,))
                renewed = time.monotonic()
            try:
                mark = rtsp.reader.read(1)
                if not mark:
                    break
                if mark != b"$":
                    rtsp.receive(mark)
                    continue
                header = rtsp.reader.read(3)
                size = int.from_bytes(header[1:], "big")
                packet = rtsp.reader.read(size)
            except socket.timeout:
                state["reason"] = "stalled"
                break
            if len(header) < 3 or len(packet) < size:
                state["reason"] = "connection-lost"
                break
            if header[0] == channel + 1:
                if len(packet) > 1 and packet[1] == 203:
                    break
                continue
            parsed = parse_rtp(packet) if header[0] == channel else None
            if parsed is None or parsed[0] != track["type"]:
                continue
            _, marker, number, clock, when, last, payload = parsed
            if sequence is not None:
                state["lost"] += (number - sequence - 1) & 0xFFFF
            sequence = number
            if units and clock != unit_clock and not flush():
                state["reason"], finished = "reached-end", True
                break
            if clock != unit_clock:
                unit_time = None
            unit_clock = clock
            unit_time = when if when is not None else unit_time
            units += joiner.feed(payload)
            if marker and not flush():
                state["reason"], finished = "reached-end", True
            elif last and marker:
                state["reason"], finished = "end-of-footage", True
        if not finished:
            flush()
    finally:
        try:
            rtsp.send("TEARDOWN", url, rtsp.login.header("TEARDOWN", url), (keep,))
        except (OSError, Failure):
            pass
        rtsp.close()
    state["damaged"] = joiner.damaged
    return state


def cmd_download(args):
    minutes = (args.end - args.start).total_seconds() / 60
    if minutes > args.max_minutes:
        raise Failure("too-long", f"The interval has {round(minutes)} minutes. Split it or raise --max-minutes.", 2)
    client = Onvif(args)
    answer = client.call("replay", f'<GetReplayUri xmlns="{REPLAY}">{stream_setup()}'
                         f'<RecordingToken>{escape(args.recording)}</RecordingToken></GetReplayUri>')
    parts = urlsplit(text_of(answer, "Uri") or "")
    try:
        port = parts.port or args.rtsp_port
    except ValueError:
        port = args.rtsp_port
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    if parts.scheme != "rtsp" or not re.fullmatch(r"/[\x21-\x7e]*", path):
        raise Failure("not-supported", "The recorder gave no plain RTSP address for the recording.")
    folder = Path(args.output_dir).expanduser().absolute()
    folder.mkdir(parents=True, exist_ok=True)
    rtsp = Rtsp(client.host, port, Login(client.login.user, os.environ["NVR_PASSWORD"]), args.timeout)
    deadline = time.monotonic() + max(300, minutes * 120)
    fd, temporary = tempfile.mkstemp(prefix=".tiandy-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as handle:
            state = replay(rtsp, rtsp.base + path, args.start, args.end, handle, 8 * 1024 ** 3, deadline)
        if not state["frames"]:
            raise Failure("no-footage", "The recorder sent no usable video for this interval.")
        name = f"{args.label}-rec-{args.start:%Y%m%dT%H%M%SZ}-{args.end:%Y%m%dT%H%M%SZ}.ts"
        final = folder / name
        number = 1
        while final.exists():
            number += 1
            final = folder / f"{name[:-3]}-{number}.ts"
        os.replace(temporary, final)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    finally:
        rtsp.close()
    digest = hashlib.sha256()
    with final.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    known = state["timed"] and state["first"] is not None
    complete = bool(known and state["first"] - args.start.timestamp() <= 5
                    and args.end.timestamp() - state["last"] <= 5
                    and not (state["gaps"] or state["lost"] or state["damaged"]))
    result = {"ok": complete, "file": str(final), "bytes": final.stat().st_size, "sha256": digest.hexdigest(),
              "delivery": GIVE, "codec": state["codec"], "frames": state["frames"], "audio": False,
              "asked": {"from": stamp(args.start), "to": stamp(args.end)},
              "received": {"from": stamp(datetime.fromtimestamp(state["first"], timezone.utc)),
                           "to": stamp(datetime.fromtimestamp(state["last"], timezone.utc))} if known else None,
              "complete": complete, "stopped": state["reason"], "gaps": state["gaps"][:100],
              "lost_packets": state["lost"], "damaged_units": state["damaged"]}
    if not known:
        result["note"] = "The recorder did not send frame times, so check the clock drawn on the picture."
    clock_note(client, result)
    return result


# --- events, movement and changes -----------------------------------------------------

def cmd_events(args):
    client = Onvif(args)
    answer = client.call("events", f'<CreatePullPointSubscription xmlns="{EVENTS}"><InitialTerminationTime>'
                         f'PT{args.seconds + 60}S</InitialTerminationTime></CreatePullPointSubscription>')
    reference = find(answer, "SubscriptionReference")
    port, path = client.place(text_of(reference, "Address"), client.services()["events"][1])
    extra = find(reference, "ReferenceParameters") if reference is not None else None
    header = "".join(ElementTree.tostring(item, encoding="unicode") for item in extra) if extra is not None else ""
    events, seen, stop = [], 0, time.monotonic() + args.seconds

    def ask(body, action):
        return client.post(port, path, body, action=action, header=(
            f'<a:Action>{action}</a:Action><a:To>http://{client.host}:{port}{escape(path)}</a:To>' + header))
    try:
        while time.monotonic() < stop:
            wait = max(1, min(5, int(client.timeout) - 1, round(stop - time.monotonic())))
            answer = ask(f'<PullMessages xmlns="{EVENTS}"><Timeout>PT{wait}S</Timeout><MessageLimit>50'
                         '</MessageLimit></PullMessages>', EVENTS + "/PullPointSubscription/PullMessagesRequest")
            found = find_all(answer, "NotificationMessage")
            for item in found:
                seen += 1
                inner = next((x for x in find_all(item, "Message") if x.get("UtcTime")), None)
                if inner is None or len(events) >= 200:
                    continue

                def values(name):
                    part = find(inner, name)
                    return {x.get("Name", "")[:60]: x.get("Value", "")[:200]
                            for x in (find_all(part, "SimpleItem") if part is not None else [])}
                events.append({"topic": text_of(item, "Topic"), "utc": inner.get("UtcTime")[:40],
                               "state": (inner.get("PropertyOperation") or "")[:20],
                               "source": values("Source"), "data": values("Data")})
            if not found:
                time.sleep(0.2)
    finally:
        try:
            ask(f'<Unsubscribe xmlns="{NOTIFY}"/>',
                "http://docs.oasis-open.org/wsn/bw-2/SubscriptionManager/UnsubscribeRequest")
        except (OSError, http.client.HTTPException, Failure):
            pass  # It expires by itself.
    result = {"ok": True, "listened_seconds": args.seconds, "received": seen, "events": events}
    clock_note(client, result)
    return result


def need_approval(args, effect):
    if not args.approved:
        raise Failure("needs-approval", f"{effect} Ask the user, then add --approved.", 2)


def cmd_ptz(args):
    if args.action == "goto" and not args.preset:
        raise Failure("missing-preset", "Pass --preset with a token from ptz presets.", 2)
    if args.action == "move" and not (args.pan or args.tilt or args.zoom):
        raise Failure("missing-direction", "Pass --pan, --tilt or --zoom.", 2)
    if args.action in {"goto", "move"}:
        need_approval(args, "This moves a camera, so it stops watching its current view.")
    client, profile = Onvif(args), f"<ProfileToken>{escape(args.profile)}</ProfileToken>"
    halt = f'<Stop xmlns="{PTZ}">{profile}<PanTilt>true</PanTilt><Zoom>true</Zoom></Stop>'
    if args.action == "presets":
        answer = client.call("ptz", f'<GetPresets xmlns="{PTZ}">{profile}</GetPresets>')
        return {"ok": True, "presets": [{"token": item.get("token"), "name": text_of(item, "Name")}
                                        for item in find_all(answer, "Preset")]}
    if args.action == "stop":
        client.call("ptz", halt)
        return {"ok": True, "stopped": True}
    if args.action == "goto":
        client.call("ptz", f'<GotoPreset xmlns="{PTZ}">{profile}<PresetToken>{escape(args.preset)}'
                    '</PresetToken></GotoPreset>')
        return {"ok": True, "moving_to": args.preset, "next": "Take a snapshot to confirm the view."}
    try:
        client.call("ptz", f'<ContinuousMove xmlns="{PTZ}">{profile}<Velocity>'
                    f'<PanTilt xmlns="{SCHEMA}" x="{args.pan:.3f}" y="{args.tilt:.3f}"/>'
                    f'<Zoom xmlns="{SCHEMA}" x="{args.zoom:.3f}"/></Velocity></ContinuousMove>')
        time.sleep(args.seconds)
    finally:
        # Also after an error or timeout: the camera may have received the order.
        try:
            client.call("ptz", halt)
        except (OSError, http.client.HTTPException, Failure) as exc:
            if isinstance(exc, Rejected) or getattr(exc, "code", "") in {"not-supported", "no-permission"}:
                raise
            raise Failure("may-still-move", "The stop order was not confirmed. Run ptz stop now.")
    return {"ok": True, "moved_seconds": args.seconds, "stopped": True,
            "next": "Take a snapshot to confirm the view."}


def cmd_set_time(args):
    client = Onvif(args)
    mode, zone = text_of(client.clock, "DateTimeType"), text_of(client.clock, "TZ")
    before = {"clock_offset_seconds": client.clock_error, "mode": mode, "time_zone": zone}
    if mode == "NTP":
        raise Failure("uses-ntp", "The recorder takes its time from NTP. Repair the NTP server or network "
                      "access instead of setting the clock by hand.", 2)
    need_approval(args, f"This moves the recorder clock by {-(client.clock_error or 0)} seconds, "
                  "which can leave a gap or overlap in recordings.")
    client.verify()
    now = datetime.now(timezone.utc)
    client.device(f'<SetSystemDateAndTime xmlns="{DEVICE}"><DateTimeType>Manual</DateTimeType><DaylightSavings>'
                  f'{"true" if text_of(client.clock, "DaylightSavings") == "true" else "false"}</DaylightSavings>'
                  + (f'<TimeZone><TZ xmlns="{SCHEMA}">{escape(zone)}</TZ></TimeZone>' if zone else "") +
                  f'<UTCDateTime><Time xmlns="{SCHEMA}"><Hour>{now.hour}</Hour><Minute>{now.minute}</Minute>'
                  f'<Second>{now.second}</Second></Time><Date xmlns="{SCHEMA}"><Year>{now.year}</Year>'
                  f'<Month>{now.month}</Month><Day>{now.day}</Day></Date></UTCDateTime></SetSystemDateAndTime>')
    after = Onvif(args).clock_error
    return {"ok": after is not None and abs(after) <= 5, "before": before, "after": {"clock_offset_seconds": after}}


def cmd_reboot(args):
    need_approval(args, "This restarts the recorder. All cameras stop recording for a few minutes.")
    client = Onvif(args)
    client.verify()
    client.device(f'<SystemReboot xmlns="{DEVICE}"/>')
    return {"ok": True, "restarting": True, "next": "Wait a few minutes, then run health. Do not repeat the order."}


def cmd_discover(args):
    address, port = "239.255.255.250", 3702
    if args.target:
        match = re.fullmatch(r"([A-Za-z0-9.-]+)(?::(\d{1,5}))?", args.target)
        if not match:
            raise Failure("invalid-host", "Use --target with an address or address:port.", 2)
        address, port = match.group(1), int(match.group(2) or 3702)
    raw = bytearray(secrets.token_bytes(16))
    raw[6], raw[8] = raw[6] & 15 | 64, raw[8] & 63 | 128
    h = raw.hex()
    probe = ('<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" '
             'xmlns:a="http://schemas.xmlsoap.org/ws/2004/08/addressing" '
             'xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery" '
             f'xmlns:n="{BASE}ver10/network/wsdl"><s:Header><a:MessageID>uuid:{h[:8]}-{h[8:12]}-{h[12:16]}-'
             f'{h[16:20]}-{h[20:]}</a:MessageID><a:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</a:To>'
             '<a:Action>http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</a:Action></s:Header><s:Body>'
             '<d:Probe><d:Types>n:NetworkVideoTransmitter</d:Types></d:Probe></s:Body></s:Envelope>').encode()
    found, stop = {}, time.monotonic() + args.seconds
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
        for _ in range(2):
            sock.sendto(probe, (address, port))
        while (left := stop - time.monotonic()) > 0 and len(found) < 500:
            sock.settimeout(left)
            try:
                data, (sender, _) = sock.recvfrom(65535)
            except socket.timeout:
                break
            except ConnectionResetError:
                continue  # Windows reports a closed port on a unicast target this way.
            if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
                continue
            try:
                root = ElementTree.fromstring(data)
            except ElementTree.ParseError:
                continue
            scopes = dict(re.findall(r"onvif://www\.onvif\.org/(name|hardware)/(\S+)", " ".join(
                (item.text or "") for item in find_all(root, "Scopes"))))
            if find(root, "ProbeMatch") is not None:
                found[sender] = {"address": sender, "name": unquote(scopes.get("name", ""))[:100],
                                 "hardware": unquote(scopes.get("hardware", ""))[:100],
                                 "services": (text_of(root, "XAddrs") or "").split()[:4]}
    return {"ok": True, "devices": sorted(found.values(), key=lambda item: item["address"]),
            "note": "Only devices with ONVIF discovery turned on, in the same network segment, can answer."}


# --- command line ---------------------------------------------------------------------

def describe(exc):
    if isinstance(exc, Failure):
        return exc.code, exc.detail
    if isinstance(exc, socket.gaierror):
        return "unknown-host", "The host name does not resolve."
    if isinstance(exc, ssl.SSLCertVerificationError):
        return "untrusted-certificate", "Check the certificate on the device, then pass --fingerprint."
    if isinstance(exc, socket.timeout):
        return "timeout", "No answer in time."
    if isinstance(exc, ConnectionRefusedError):
        return "refused", "Nothing listens on that port."
    if isinstance(exc, http.client.IncompleteRead):
        return "truncated", "The connection closed before the whole answer arrived."
    if isinstance(exc, http.client.HTTPException):
        return "bad-answer", type(exc).__name__
    return "io-error", exc.strerror or type(exc).__name__


def build_parser():
    parser = argparse.ArgumentParser(description="Read-only checks for a Tiandy NVR.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--timeout", type=float, default=15.0, help="seconds per request, 1 to 120")
    common.add_argument("--https", action="store_true", help="use HTTPS for web requests")
    common.add_argument("--fingerprint", type=fingerprint, help="accept only this SHA-256 certificate")
    common.add_argument("--rtsp-port", type=port_number, default=554)
    common.add_argument("--allow-public", action="store_true", help="permit a login to a public address")
    soap = argparse.ArgumentParser(add_help=False)
    soap.add_argument("--onvif-port", type=port_number)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("probe", parents=[common], help="ports and services, sends no login")
    snapshot = commands.add_parser("snapshot", parents=[common], help="save one JPEG per channel")
    snapshot.add_argument("--channels", type=channel_list, required=True, help="for example 1,3,5-8")
    snapshot.add_argument("--output-dir", help="keep the pictures here, never cleaned. "
                          "Without it they go to a private folder that cleans itself")
    snapshot.add_argument("--keep-hours", type=int, default=24, help="for the private folder, 1 to 720")
    snapshot.add_argument("--label", default="nvr", help="file name prefix")
    cleanup = commands.add_parser("cleanup", help="delete temporary pictures made by this helper")
    cleanup.add_argument("--keep-hours", type=int, default=24)
    cleanup.add_argument("--all", action="store_true", help="also those not expired yet")
    cleanup.add_argument("--dry-run", action="store_true")
    streams = commands.add_parser("streams", parents=[common], help="check RTSP main and sub streams")
    streams.add_argument("--channels", type=channel_list, required=True)
    health = commands.add_parser("health", parents=[common, soap], help="one verdict for monitoring")
    health.add_argument("--channels", type=channel_list, required=True)
    health.add_argument("--gap", type=float, default=3.0, help="seconds between the two pictures compared")
    health.add_argument("--max-clock-error", type=int, default=30)
    health.add_argument("--no-onvif", action="store_true", help="skip the clock check")
    onvif = commands.add_parser("onvif", parents=[common, soap], help="model, clock, services, profiles")
    onvif.add_argument("--max-profiles", type=int, default=32)
    recordings = commands.add_parser("recordings", parents=[common, soap],
                                     help="what is recorded, and the gaps in an interval")
    recordings.add_argument("--recording", type=token_text, help="token of one recording")
    download = commands.add_parser("download", parents=[common, soap], help="save a recording as video")
    download.add_argument("--recording", type=token_text, required=True)
    download.add_argument("--output-dir", required=True)
    download.add_argument("--label", default="nvr")
    download.add_argument("--max-minutes", type=int, default=60)
    for item, needed in ((recordings, False), (download, True)):
        item.add_argument("--from", dest="start", type=moment, required=needed,
                          help="2026-01-31T14:00, local time unless it ends in Z or +02:00")
        item.add_argument("--to", dest="end", type=moment, required=needed)
    events = commands.add_parser("events", parents=[common, soap], help="listen to live events")
    events.add_argument("--seconds", type=int, default=30, help="1 to 600")
    ptz = commands.add_parser("ptz", parents=[common, soap], help="presets and camera movement")
    ptz.add_argument("action", choices=["presets", "goto", "move", "stop"])
    ptz.add_argument("--profile", type=token_text, required=True, help="token shown by onvif")
    ptz.add_argument("--preset", type=token_text)
    for name in ("pan", "tilt", "zoom"):
        ptz.add_argument("--" + name, type=float, default=0.0, help="speed from -1 to 1")
    ptz.add_argument("--seconds", type=float, default=0.5, help="movement time, 0.1 to 5")
    set_time = commands.add_parser("set-time", parents=[common, soap], help="copy this computer's clock")
    reboot = commands.add_parser("reboot", parents=[common, soap], help="restart, interrupts recording")
    for item in (ptz, set_time, reboot):
        item.add_argument("--approved", action="store_true", help="only after the user agreed to this action")
    discover = commands.add_parser("discover", help="find ONVIF devices on the local network, no login")
    discover.add_argument("--target", help="ask one address instead of the whole network")
    discover.add_argument("--seconds", type=int, default=4, help="1 to 30")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not 1 <= getattr(args, "keep_hours", 24) <= 720:
        parser.error("--keep-hours goes from 1 to 720")
    if not 1 <= getattr(args, "timeout", 15) <= 120:
        parser.error("--timeout goes from 1 to 120")
    if getattr(args, "fingerprint", None) and not args.https:
        parser.error("--fingerprint needs --https")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", getattr(args, "label", "nvr")):
        parser.error("--label accepts letters, digits, - and _")
    if not 1 <= getattr(args, "max_profiles", 1) <= 1000:
        parser.error("--max-profiles goes from 1 to 1000")
    if getattr(args, "start", None) and getattr(args, "end", None) and args.start >= args.end:
        parser.error("--from must be before --to")
    limits = {"events": (1, 600), "discover": (1, 30), "ptz": (0.1, 5)}.get(args.command)
    if limits and not limits[0] <= args.seconds <= limits[1]:
        parser.error(f"--seconds goes from {limits[0]} to {limits[1]}")
    if args.command == "ptz" and not all(-1 <= getattr(args, k) <= 1 for k in ("pan", "tilt", "zoom")):
        parser.error("--pan, --tilt and --zoom go from -1 to 1")
    if args.command == "health" and not 0 <= args.gap <= 60:
        parser.error("--gap goes from 0 to 60")
    if args.command == "download" and not 1 <= args.max_minutes <= 1440:
        parser.error("--max-minutes goes from 1 to 1440")
    command = {"probe": cmd_probe, "snapshot": cmd_snapshot, "streams": cmd_streams,
               "onvif": cmd_onvif, "cleanup": cmd_cleanup, "health": cmd_health,
               "recordings": cmd_recordings, "download": cmd_download, "events": cmd_events,
               "ptz": cmd_ptz, "set-time": cmd_set_time, "reboot": cmd_reboot,
               "discover": cmd_discover}[args.command]
    try:
        result = command(args)
    except (OSError, http.client.HTTPException, Failure) as exc:
        code, detail = describe(exc)
        result = {"ok": False, "error": code, "detail": detail, "exit": getattr(exc, "exit_code", 1)}
    code = result.pop("exit", 0 if result["ok"] else 1)
    print(json.dumps({"command": args.command, **result}, ensure_ascii=True, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
