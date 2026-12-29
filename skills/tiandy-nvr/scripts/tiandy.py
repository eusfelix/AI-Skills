#!/usr/bin/env python3
"""Read-only helper for Tiandy NVRs: probe, snapshot, streams, onvif, cleanup.

Reads NVR_HOST, NVR_PORT, NVR_USER and NVR_PASSWORD from the environment, normally
supplied by secrets-vault. Python 3.9+, standard library only. Prints one JSON object.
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
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree
from xml.sax.saxutils import escape

MAX_IMAGE = 10 * 1024 * 1024
MAX_TEXT = 1024 * 1024
MAX_CHANNEL = 320
AGENT = "tiandy-nvr-helper"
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

    def __init__(self, user, password):
        self.user, self._password = user, password
        self.scheme, self.params, self.count, self.proven = None, {}, 0, False

    def learn(self, headers):
        found = parse_challenges(headers)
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
    """Just enough RTSP for OPTIONS and DESCRIBE. It never starts playback."""

    def __init__(self, host, port, login, timeout):
        self.base = f"rtsp://{f'[{host}]' if ':' in host else host}:{port}"
        self.host, self.port, self.login, self.timeout = host, port, login, timeout
        self.sock, self.reader, self.seq = None, None, 0

    def close(self):
        for item in (self.reader, self.sock):
            if item is not None:
                item.close()
        self.sock = self.reader = None

    def exchange(self, method, url, auth):
        if self.sock is None:
            self.sock = socket.create_connection((self.host, self.port), self.timeout)
            self.reader = self.sock.makefile("rb")
        self.seq += 1
        lines = [f"{method} {url} RTSP/1.0", f"CSeq: {self.seq}", f"User-Agent: {AGENT}"]
        if method == "DESCRIBE":
            lines.append("Accept: application/sdp")
        if auth:
            lines.append(f"Authorization: {auth}")
        self.sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("utf-8"))
        match = re.match(rb"RTSP/\d\.\d (\d{3})", self.reader.readline(4096))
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
        challenges = [value for name, value in headers if name == "www-authenticate"]
        if fields.get("connection", "").lower() == "close":
            self.close()
        return int(match.group(1)), challenges, body

    def call(self, method, path):
        url = self.base + path
        for _ in range(3):
            auth = self.login.header(method, url) if self.login else None
            try:
                try:
                    status, challenges, body = self.exchange(method, url, auth)
                except (ConnectionError, Failure):
                    # The device may drop an idle session between requests.
                    if self.seq <= 1:
                        raise
                    self.close()
                    self.seq = 0
                    status, challenges, body = self.exchange(method, url, auth)
            except BaseException:
                self.close()
                raise
            if status != 401 or self.login is None:
                if auth and status < 400:
                    self.login.proven = True
                return status, body
            self.login.retry(auth is not None, challenges)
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
        status, _, data = http_call(connection, login, "GET", SNAPSHOT.format(number),
                                    MAX_IMAGE, args.timeout, headers={"Accept": "image/jpeg"})
        if status != 200:
            code = {403: "no-permission", 404: "not-found"}.get(status, "http-error")
            if 300 <= status < 400:
                code = "redirected"
            raise Failure(code, f"HTTP {status}")
        width, height = jpeg_size(data)
        if login.scheme is None:
            anonymous.append(number)
        now = datetime.now(timezone.utc)
        path = save_image(folder, f"{args.label}-ch{number:02d}-{now:%Y%m%dT%H%M%SZ}.jpg", data)
        return {"file": str(path), "width": width, "height": height, "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(), "taken_utc": now.isoformat(timespec="seconds")}

    try:
        result = each_channel(args.channels, take)
    finally:
        connection.close()
    result["login"] = login.scheme or "none"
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
            status, body = rtsp.call("DESCRIBE", path)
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


SOAP = ('<?xml version="1.0" encoding="utf-8"?><s:Envelope '
        'xmlns:s="http://www.w3.org/2003/05/soap-envelope">{}<s:Body>{}</s:Body></s:Envelope>')
DEVICE = "http://www.onvif.org/ver10/device/wsdl"
MEDIA = "http://www.onvif.org/ver10/media/wsdl"
SCHEMA = "http://www.onvif.org/ver10/schema"
WSSE = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-"


def local(element):
    return element.tag.rpartition("}")[2]


def find(element, *names):
    """Walk down by local names, ignoring vendor namespace prefixes."""
    for name in names:
        element = next((item for item in element.iter() if local(item) == name), None)
        if element is None:
            return None
    return element


def text_of(element, *names):
    item = find(element, *names) if element is not None else None
    return (item.text or "").strip()[:300] if item is not None else None


class Onvif:
    def __init__(self, host, login, password, timeout):
        self.host, self.login, self.timeout = host, login, timeout
        self._password, self.offset = password, 0.0

    def security(self):
        created = datetime.fromtimestamp(time.time() + self.offset, timezone.utc)
        stamp, nonce = f"{created:%Y-%m-%dT%H:%M:%SZ}", secrets.token_bytes(16)
        digest = hashlib.sha1(nonce + stamp.encode() + self._password.encode("utf-8")).digest()
        return (f'<s:Header><w:Security s:mustUnderstand="1" xmlns:w="{WSSE}wssecurity-secext-1.0.xsd" '
                f'xmlns:u="{WSSE}wssecurity-utility-1.0.xsd"><w:UsernameToken>'
                f'<w:Username>{escape(self.login.user)}</w:Username><w:Password Type="{WSSE}'
                f'username-token-profile-1.0#PasswordDigest">{base64.b64encode(digest).decode()}</w:Password>'
                f'<w:Nonce EncodingType="{WSSE}soap-message-security-1.0#Base64Binary">'
                f'{base64.b64encode(nonce).decode()}</w:Nonce><u:Created>{stamp}</u:Created>'
                f'</w:UsernameToken></w:Security></s:Header>')

    def call(self, port, path, body, signed=True):
        envelope = SOAP.format(self.security() if signed else "", body).encode("utf-8")
        connection = http.client.HTTPConnection(self.host, port, timeout=self.timeout)
        try:
            status, _, data = http_call(connection, self.login if signed else None, "POST", path,
                                        MAX_TEXT, self.timeout, envelope,
                                        {"Content-Type": "application/soap+xml; charset=utf-8"})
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
            words = " ".join(filter(None, (item.text for item in fault.iter())))
            if re.search(r"(?i)not\s*authorized|FailedAuthentication", words):
                raise Rejected("ONVIF refused the login. It may need its own user. Do not retry.")
            raise Failure("onvif-fault", " ".join(words.split())[:200])
        if status != 200:
            raise Failure("http-error", f"HTTP {status}")
        return root


def cmd_onvif(args):
    host, port, login = target(args)
    client = Onvif(host, login, os.environ["NVR_PASSWORD"], args.timeout)
    ports = [args.onvif_port] if args.onvif_port else list(dict.fromkeys(
        ([] if args.https else [port]) + [80, 8082]))
    path, tried, answer = "/onvif/device_service", {}, None
    for port in ports:
        try:
            answer = client.call(port, path, f'<GetSystemDateAndTime xmlns="{DEVICE}"/>', signed=False)
            break
        except (OSError, http.client.HTTPException, Failure) as exc:
            tried[str(port)] = describe(exc)[0]
    if answer is None:
        raise Failure("no-onvif", "No ONVIF service answered: " +
                      ", ".join(f"{k} {v}" for k, v in tried.items()))
    result = {"ok": True, "port": port}
    clock = find(answer, "UTCDateTime")
    try:
        device = datetime(*(int(text_of(clock, part)) for part in
                            ("Year", "Month", "Day", "Hour", "Minute", "Second")), tzinfo=timezone.utc)
        client.offset = device.timestamp() - time.time()
        result["clock_offset_seconds"] = round(client.offset)
    except (TypeError, ValueError):
        result["clock_offset_seconds"] = None
    info = client.call(port, path, f'<GetDeviceInformation xmlns="{DEVICE}"/>')
    result["device"] = {key: text_of(info, tag) for key, tag in
                        (("manufacturer", "Manufacturer"), ("model", "Model"), ("firmware", "FirmwareVersion"))}
    found = client.call(port, path, f'<GetCapabilities xmlns="{DEVICE}"><Category>Media</Category></GetCapabilities>')
    address = urlsplit(text_of(found, "Media", "XAddr") or "")
    # Only the path and port come from the device. The login never goes to another host.
    media_path = address.path or "/onvif/media_service"
    try:
        media_port = address.port or port
    except ValueError:
        media_port = port
    if not re.fullmatch(r"/[\x21-\x7e]*", media_path):
        raise Failure("bad-answer", "The ONVIF media address is invalid.")
    profiles = client.call(media_port, media_path, f'<GetProfiles xmlns="{MEDIA}"/>')
    result["profiles"] = []
    items = [item for item in profiles.iter() if local(item) == "Profiles"]
    for item in items[:args.max_profiles]:
        token, encoder = item.get("token", ""), find(item, "VideoEncoderConfiguration")
        entry = {"token": token[:100], "name": text_of(item, "Name"),
                 "codec": text_of(encoder, "Encoding"), "width": text_of(encoder, "Resolution", "Width"),
                 "height": text_of(encoder, "Resolution", "Height")}
        try:
            uri = client.call(media_port, media_path, (
                f'<GetStreamUri xmlns="{MEDIA}"><StreamSetup><Stream xmlns="{SCHEMA}">RTP-Unicast</Stream>'
                f'<Transport xmlns="{SCHEMA}"><Protocol>RTSP</Protocol></Transport></StreamSetup>'
                f'<ProfileToken>{escape(token)}</ProfileToken></GetStreamUri>'))
            entry["url"] = re.sub(r"(?<=://)[^/@]*@", "", text_of(uri, "MediaUri", "Uri") or "") or None
        except Rejected:
            raise
        except (OSError, http.client.HTTPException, Failure) as exc:
            entry["error"] = describe(exc)[0]
            result["ok"] = False
        result["profiles"].append(entry)
    if len(items) > args.max_profiles:
        result["profiles_not_shown"] = len(items) - args.max_profiles
    return result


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
    onvif = commands.add_parser("onvif", parents=[common], help="model, clock, profiles, stream addresses")
    onvif.add_argument("--onvif-port", type=port_number)
    onvif.add_argument("--max-profiles", type=int, default=32)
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
    command = {"probe": cmd_probe, "snapshot": cmd_snapshot,
               "streams": cmd_streams, "onvif": cmd_onvif, "cleanup": cmd_cleanup}[args.command]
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
