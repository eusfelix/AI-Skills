#!/usr/bin/env python3
"""Helper for Hikvision NVRs and DVRs over ISAPI and RTSP.

Reads NVR_HOST, NVR_PORT, NVR_USER and NVR_PASSWORD from the environment, normally
supplied by secrets-vault. Python 3.9+, standard library only. Prints one JSON object.
Everything reads, except set, ptz-preset and reboot. Those three print a plan and act
only when they are called again with the matching --confirm code.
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
import shutil
import socket
import ssl
import stat
import tempfile
import time
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit
from xml.etree import ElementTree
from xml.parsers import expat
from xml.sax.saxutils import escape

MAX_IMAGE = 20 * 1024 * 1024
MAX_TEXT = 4 * 1024 * 1024
MAX_CHANNEL = 256
GB = 1024 ** 3
AGENT = "hikvision-nvr-helper"
CACHE = (".ai-skills-cache", "hikvision-nvr")
CACHE_FILES = 500
ELSEWHERE = " Use no messaging service unless the user named it for this request."
SHOW_PICTURE = ("Paste each markdown line unchanged, on its own line, in the reply. "
                "This is the only way to show it, so try no other." + ELSEWHERE)
GIVE_PATH = "Give the full path in this conversation." + ELSEWHERE
CACHE_BYTES = 10 * GB
OWN_FILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}-ch\d{2,3}-\d{8}T\d{6}(?:Z\.jpg|(?:-\d{1,4})?\.(?:mpg|mp4|dat))")
OWN_TEMPORARY = re.compile(r"\.hikvision-[A-Za-z0-9_]+\.tmp")
PORTS = {80: "http", 443: "https", 554: "rtsp", 8000: "sdk-ivms", 8443: "sdk-tls",
         23: "telnet", 22: "ssh"}
SECRET = re.compile(r"(?i)passw|secret|(?:encrypt|verif|private|access|activat).*(?:key|code)|serialno|serialnumber|^key$|"
                    r"macaddress|token|community")
DISK_OK = {"ok", "idle", "sleeping"}
# Reads that return whole configurations or logins.
NO_READ = re.compile(r"(?i)configurationdata|ipcconfig|certificate|/keys?\b|guid|/challenge")
# Changes that erase, lock out or replace the software stay in the menus.
NO_WRITE = re.compile(r"(?i)/ContentMgmt/(?:Storage|InputProxy)|/Security/|factory|updatefirmware|activate|"
                      r"configurationdata|/System/Network/(?:interfaces|ipfilter|bond)|/reboot|/shutdown|certificate")


class Failure(Exception):
    """A problem reported by code. The detail never contains credentials."""

    def __init__(self, code, detail="", exit_code=1):
        super().__init__(code)
        self.code, self.detail, self.exit_code = code, detail, exit_code


class Rejected(Failure):
    def __init__(self, detail="Stop here. Repeated wrong logins lock the account or this address."):
        super().__init__("login-rejected", detail, 3)


def lock_details(data):
    """Hikvision usually says in the 401 body how many attempts are left."""
    found = re.findall(rb"<(lockStatus|unlockTime|retryLoginTime|retryTimes|resLockTime)>\s*([\w-]{1,20})\s*<", data[:20000])
    return ", ".join(f"{k.decode()} {v.decode()}" for k, v in found)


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


def read_body(response, limit, timeout, sink=None):
    """Read a whole body, or stream it to sink. Only a stream may take longer than timeout."""
    chunks, size, deadline = [], 0, time.monotonic() + timeout
    while True:
        if sink is None and time.monotonic() > deadline:
            raise Failure("timeout", "The device did not finish its answer in time.")
        chunk = response.read1(65536)
        if not chunk:
            break
        size += len(chunk)
        if size > limit:
            raise Failure("too-large", f"The answer exceeds {limit} bytes.")
        if sink is None:
            chunks.append(chunk)
        else:
            sink(chunk)
    if response.length:
        raise Failure("truncated", "The connection closed before the whole answer arrived.")
    response.close()  # read1 leaves it open, which would block the next request.
    return b"".join(chunks)


class Web:
    """One authenticated connection to the ISAPI service. Never follows a redirect."""

    def __init__(self, args, host, port, login):
        self.login, self.timeout, self.used = login, args.timeout, False
        self.connection = open_http(host, port, args.timeout, args.https, args.fingerprint)

    def close(self):
        self.connection.close()

    def send(self, method, path, body, headers, repeat):
        try:
            self.connection.request(method, path, body=body, headers=headers)
            return self.connection.getresponse()
        except (http.client.RemoteDisconnected, ConnectionError):
            # The device drops idle connections. A change is never sent twice.
            self.connection.close()
            if not (self.used and repeat):
                raise
            self.connection.request(method, path, body=body, headers=headers)
            return self.connection.getresponse()

    def call(self, method, path, body=None, limit=MAX_TEXT, sink=None, stream=None):
        repeat = method != "PUT"
        for _ in range(3):
            auth = self.login.header(method, path) if self.login else None
            headers = {"User-Agent": AGENT}
            if body is not None:
                headers["Content-Type"] = "application/xml; charset=UTF-8"
            if auth:
                headers["Authorization"] = auth
            try:
                response = self.send(method, path, body, headers, repeat)
                self.used = True
                good = response.status in (200, 201)
                if good and stream:
                    if self.login:
                        self.login.proven = True
                    return response.status, response.headers, stream(response)
                data = read_body(response, limit if good else MAX_TEXT, self.timeout, sink if good else None)
            except BaseException:
                self.connection.close()
                raise
            if response.status != 401 or self.login is None:
                if auth and response.status < 400:
                    self.login.proven = True
                return response.status, response.headers, data
            try:
                self.login.retry(auth is not None, response.headers.get_all("WWW-Authenticate") or [])
            except Rejected as exc:
                more = lock_details(data)
                raise Rejected(exc.detail + (f" Device says: {more}." if more else ""))
        raise Rejected()

    def ask(self, method, path, body=None, **options):
        """Call and turn every refusal into a Failure that names the device's own reason."""
        for attempt in (0, 1):
            status, headers, data = self.call(method, path, body, **options)
            if status in (200, 201):
                return data
            reason = refusal(data)
            if method != "PUT" and attempt == 0 and (status == 503 or "busy" in reason.lower()):
                time.sleep(1)
                continue
            break
        code = {403: "no-permission", 404: "not-found", 405: "not-supported", 503: "busy"}.get(status, "http-error")
        if 300 <= status < 400:
            code = "redirected"
        if re.search(r"(?i)privilege|permission", reason):
            code = "no-permission"
        elif re.search(r"(?i)not\s*support|badurl", reason):
            code = "not-supported"
        raise Failure(code, f"HTTP {status}" + (f", {reason}" if reason else ""))

    def xml(self, path):
        return parse_xml(self.ask("GET", path))


def refusal(data):
    """statusString and subStatusCode of a ResponseStatus, in XML or JSON."""
    found = re.findall(rb"(?:<|\")(statusString|subStatusCode)\"?\s*[>:]\s*\"?([^<\"]{1,60})", data[:20000])
    return " / ".join(v.decode("utf-8", "replace").strip() for _, v in found)


def parse_xml(data):
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise Failure("bad-answer", "The answer contains a document type.")
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError:
        raise Failure("not-isapi", "The device answered with something other than XML.")


def local(element):
    return element.tag.rpartition("}")[2]


def child(element, *names):
    for name in names:
        element = next((item for item in element if local(item) == name), None)
        if element is None:
            return None
    return element


def text(element, *names):
    item = child(element, *names) if element is not None else None
    value = (item.text or "").strip() if item is not None else ""
    return value[:200] or None


def items(root, name):
    return [item for item in root.iter() if local(item) == name]


def number(value):
    return int(value) if value and re.fullmatch(r"\d{1,18}", value) else None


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
            raise Failure("public-address", "The recorder is on a public address. Use a VPN, or pass "
                          "--allow-public after the user accepts the exposure.", 2)
    return host, port, Login(user, password)


# --- device facts ---------------------------------------------------------------------

def session(args):
    host, port, login = target(args)
    return host, port, login, Web(args, host, port, login)


def optional(web, path, notes):
    """Read something a model or a limited user may not offer. A refused login still stops."""
    try:
        return web.xml(path)
    except Rejected:
        raise
    except (OSError, http.client.HTTPException, Failure) as exc:
        code, detail = describe(exc)
        notes[path] = f"{code}: {detail}"
        return None


def clock_of(root, asked):
    """Clock facts. offset_minutes is the recorder's own distance from UTC."""
    raw = text(root, "localTime")
    facts = {"local_time": raw, "mode": text(root, "timeMode"), "time_zone": text(root, "timeZone"),
             "utc_offset_minutes": None, "clock_error_seconds": None}
    try:
        value = datetime.fromisoformat((raw or "").replace("Z", "+00:00"))
    except ValueError:
        return facts
    if value.tzinfo:
        facts["utc_offset_minutes"] = round(value.utcoffset().total_seconds() / 60)
        facts["clock_error_seconds"] = round(value.timestamp() - asked)
    return facts


def read_clock(web, notes):
    before = time.time()
    root = optional(web, "/ISAPI/System/time", notes)
    return clock_of(root, (before + time.time()) / 2) if root is not None else None


def device_of(root):
    return {key: text(root, tag) for key, tag in (("name", "deviceName"), ("model", "model"),
            ("firmware", "firmwareVersion"), ("build", "firmwareReleasedDate"), ("type", "deviceType"))}


def list_channels(web, notes):
    """Analog inputs and network cameras under the numbers that the recorder uses."""
    found = {}
    analog = optional(web, "/ISAPI/System/Video/inputs/channels", notes)
    for item in items(analog, "VideoInputChannel") if analog is not None else []:
        channel = number(text(item, "id"))
        if channel:
            found[channel] = {"channel": channel, "name": text(item, "name"), "kind": "analog",
                              "enabled": text(item, "videoInputEnabled"), "signal": text(item, "resDesc")}
    proxy = optional(web, "/ISAPI/ContentMgmt/InputProxy/channels", notes)
    for item in items(proxy, "InputProxyChannel") if proxy is not None else []:
        channel = number(text(item, "id"))
        if channel:
            source = child(item, "sourceInputPortDescriptor")
            found[channel] = {"channel": channel, "name": text(item, "name"), "kind": "network",
                              "address": text(source, "ipAddress") or text(source, "hostName"),
                              "protocol": text(source, "proxyProtocol"), "online": None}
    status = optional(web, "/ISAPI/ContentMgmt/InputProxy/channels/status", notes) if proxy is not None else None
    for item in items(status, "InputProxyChannelStatus") if status is not None else []:
        channel = number(text(item, "id"))
        if channel in found:
            online = (text(item, "online") or "").lower()
            found[channel]["online"] = {"true": True, "false": False}.get(online)
            reason = text(item, "chanDetectResult")
            if reason:
                found[channel]["result"] = reason
    return [found[key] for key in sorted(found)]


def list_disks(web, notes):
    root = optional(web, "/ISAPI/ContentMgmt/Storage", notes)
    if root is None:
        return None
    return [{"id": text(item, "id"), "name": text(item, "hddName"), "type": text(item, "hddType"),
             "status": text(item, "status"), "access": text(item, "property"),
             "capacity_mb": number(text(item, "capacity")), "free_mb": number(text(item, "freeSpace"))}
            for item in items(root, "hdd") + items(root, "nas")]


def cmd_info(args):
    _, _, _, web = session(args)
    notes = {}
    try:
        device = web.xml("/ISAPI/System/deviceInfo")
        clock, status = read_clock(web, notes), optional(web, "/ISAPI/System/status", notes)
    finally:
        web.close()
    result = {"ok": True, "device": device_of(device), "clock": clock}
    if status is not None:
        result["load"] = {"uptime_seconds": number(next((i.text for i in items(status, "deviceUpTime")), None)),
                          "cpu_percent": [i.text for i in items(status, "cpuUtilization")][:8],
                          "memory_mb": [i.text for i in items(status, "memoryUsage")][:8]}
    return {**result, "not_available": notes} if notes else result


def cmd_channels(args):
    _, _, _, web = session(args)
    notes = {}
    try:
        channels = list_channels(web, notes)
    finally:
        web.close()
    if not channels:
        raise Failure("no-channels", "; ".join(f"{k} {v}" for k, v in notes.items())[:400])
    return {"ok": True, "channels": channels, **({"not_available": notes} if notes else {})}


def cmd_health(args):
    """One read-only round: clock, disks, cameras, recent recordings, UPnP."""
    _, _, _, web = session(args)
    notes, findings = {}, []

    def finding(level, code, detail):
        findings.append({"level": level, "code": code, "detail": detail})

    try:
        device = device_of(web.xml("/ISAPI/System/deviceInfo"))
        clock, disks, channels = read_clock(web, notes), list_disks(web, notes), list_channels(web, notes)
        if clock and clock["clock_error_seconds"] is not None and abs(clock["clock_error_seconds"]) > 60:
            finding("warning", "clock-wrong", f"{clock['clock_error_seconds']} seconds from this computer")
        if clock and (clock["mode"] or "").lower() == "manual":
            finding("info", "no-ntp", "The clock is set by hand and will drift.")
        if disks == []:
            finding("critical", "no-disk", "The recorder reports no disk.")
        for disk in disks or []:
            if (disk["status"] or "").lower() not in DISK_OK:
                finding("critical", "disk-problem", f"disk {disk['id']}: {disk['status']}")
            elif (disk["access"] or "RW").upper() not in {"RW", "REDUND"}:
                finding("warning", "disk-not-writable", f"disk {disk['id']}: {disk['access']}")
        for item in channels:
            if item.get("online") is False:
                finding("critical", "camera-offline", f"channel {item['channel']}: {item.get('result') or 'offline'}")
            elif "no video" in (item.get("signal") or "").lower():
                finding("warning", "no-signal", f"channel {item['channel']}: {item['signal']}")
        checked = [item["channel"] for item in channels if item.get("online") is not False
                   and item.get("enabled") != "false" and "no video" not in (item.get("signal") or "").lower()]
        recording, offset = {}, (clock or {}).get("utc_offset_minutes") or 0
        now = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(
            minutes=offset, seconds=(clock or {}).get("clock_error_seconds") or 0)
        for channel in checked if args.hours else []:
            # A margin of the UTC offset makes the answer independent of the time base.
            spare = timedelta(hours=args.hours, minutes=abs(offset))
            try:
                matches, _ = search(web, channel, now - spare, now + timedelta(minutes=abs(offset) + 5), 1)
            except Rejected:
                raise
            except (OSError, http.client.HTTPException, Failure) as exc:
                notes[f"recordings of channel {channel}"] = ": ".join(describe(exc))
                if getattr(exc, "code", "") in {"no-permission", "not-supported"}:
                    break
                continue
            recording[str(channel)] = bool(matches)
            if not matches:
                finding("warning", "no-recent-recording", f"channel {channel}: nothing in about {args.hours} hours. "
                        "Normal for motion recording without motion")
        upnp = optional(web, "/ISAPI/System/Network/UPnP", notes)
        if upnp is not None and (text(upnp, "enabled") or "").lower() == "true":
            finding("warning", "upnp-on", "The recorder may open ports on the router by itself.")
    finally:
        web.close()
    order = {"critical": 0, "warning": 1, "info": 2}
    findings.sort(key=lambda item: order[item["level"]])
    return {"ok": True, "healthy": not any(f["level"] != "info" for f in findings) and not notes,
            "findings": findings, "device": device, "clock": clock, "disks": disks,
            "channels": channels, "recorded_recently": recording, "not_checked": notes}


def cmd_probe(args):
    host, port, _ = target(args, with_login=False)
    result = {"ports": {}}
    for item in dict.fromkeys([port, args.rtsp_port, *PORTS]):
        label = PORTS.get(item, "configured-web" if item == port else "rtsp")
        try:
            socket.create_connection((host, item), min(args.timeout, 3)).close()
            state = "open"
        except ConnectionRefusedError:
            state = "closed"
        except socket.timeout:
            state = "no-answer"
        except OSError as exc:
            if isinstance(exc, socket.gaierror):
                raise
            state = "unreachable"
        result["ports"][str(item)] = {"use": label, "state": state}
    if result["ports"][str(port)]["state"] == "open":
        web = Web(args, host, port, None)
        try:
            status, headers, _ = web.call("GET", "/ISAPI/System/deviceInfo")
            schemes = sorted(parse_challenges(headers.get_all("WWW-Authenticate") or []))
            result["isapi"] = {"status": status, "asks_for": schemes, "answers": status in (200, 401)}
            if status == 200:
                result["warning"] = "The device gives its details without a login."
        except (OSError, http.client.HTTPException, Failure) as exc:
            result["isapi"] = {"error": describe(exc)[0]}
        finally:
            web.close()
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


# --- files ----------------------------------------------------------------------------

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
        return {"would_delete" if dry_run else "deleted": 0, "bytes": 0, "remaining": 0}
    now, own, doomed = time.time(), [], []
    for path in folder.iterdir():
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(info.st_mode):
            continue
        age = (now - info.st_mtime) / 3600
        if OWN_FILE.fullmatch(path.name):
            own.append((info.st_mtime, info.st_size, path, age))
        elif OWN_TEMPORARY.fullmatch(path.name) and age > 1:
            doomed.append((info.st_size, path))
    own.sort(key=lambda item: item[0], reverse=True)
    kept = total = 0
    for position, (_, size, path, age) in enumerate(own):
        total += size
        # The limits spare the last hour, which may belong to another running task.
        crowded = (position >= CACHE_FILES or total > CACHE_BYTES) and age > 1
        if everything or age > hours or crowded:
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


def output_folder(args):
    if args.output_dir:
        folder = Path(args.output_dir).expanduser().absolute()
        folder.mkdir(parents=True, exist_ok=True)
        return folder, {"kept": "until the user deletes them"}
    folder = cache_folder(create=True)
    cleaned = clean(folder, args.keep_hours)
    return folder, {"kept": f"{args.keep_hours} hours", "cleaned": cleaned}


def save(folder, name, write):
    """Write to a temporary file and rename it, so an interrupted run leaves no half file."""
    fd, temporary = tempfile.mkstemp(prefix=".hikvision-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as handle:
            chosen = write(handle)
        path = folder / (chosen or name)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return path


# --- pictures and live streams --------------------------------------------------------

def each_channel(numbers, action):
    """Run action for every channel, but stop everything when the login is refused."""
    results, code = [], 0
    for position, channel in enumerate(numbers):
        entry = {"channel": channel}
        try:
            entry.update(action(channel))
            entry["ok"] = True
        except (OSError, http.client.HTTPException, Failure) as exc:
            entry["ok"] = False
            entry["error"], entry["detail"] = describe(exc)
            code = 1
            if isinstance(exc, Rejected):
                results.append(entry)
                return {"ok": False, "exit": 3, "channels": results, "not_tried": numbers[position + 1:]}
        results.append(entry)
    return {"ok": not code, "exit": code, "channels": results}


def picture_markdown(channel, path):
    """An image line for the reply. Markdown can drop a backslash, so it uses forward slashes."""
    return f"![Camera {channel}]({quote(str(path).replace(os.sep, '/'), safe='/:')})"


def cmd_snapshot(args):
    host, port, login, web = session(args)
    folder, kept = output_folder(args)
    stream = {"main": 1, "sub": 2}[args.stream]
    anonymous = []

    def take(channel):
        track = channel * 100 + stream
        paths = [f"/ISAPI/Streaming/channels/{track}/picture",
                 f"/ISAPI/ContentMgmt/StreamingProxy/channels/{track}/picture"]
        for path in paths:
            try:
                data = web.ask("GET", path, limit=MAX_IMAGE)
                break
            except Failure as exc:
                # Only another address of the same picture, never another login.
                if isinstance(exc, Rejected) or exc.code not in {"not-found", "not-supported"}:
                    raise
                if path == paths[-1]:
                    raise first
                first = exc
        width, height = jpeg_size(data)
        if login.scheme is None:
            anonymous.append(channel)
        now = datetime.now(timezone.utc)
        file = save(folder, f"{args.label}-ch{channel:02d}-{now:%Y%m%dT%H%M%SZ}.jpg",
                    lambda handle: handle.write(data) and None)
        return {"file": str(file), "markdown": picture_markdown(channel, file), "width": width, "height": height, "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(), "taken_utc": now.isoformat(timespec="seconds")}

    try:
        result = each_channel(args.channels, take)
    finally:
        web.close()
    result.update(kept, delivery=SHOW_PICTURE)
    if anonymous:
        result["warning"] = "The recorder served pictures without asking for a login."
    return result


def cmd_streams(args):
    host, _, login = target(args)
    rtsp = Rtsp(host, args.rtsp_port, login, args.timeout)

    def look(channel):
        streams = {}
        for index, name in ((1, "main"), (2, "sub")):
            path = f"/Streaming/Channels/{channel * 100 + index}"
            status, body = rtsp.call("DESCRIBE", path)
            streams[name] = {"url": rtsp.base + path, "status": status}
            if status == 200:
                streams[name]["tracks"] = parse_sdp(body)
        if not any(s["status"] == 200 for s in streams.values()):
            raise Failure("no-stream", ", ".join(f"{k} {v['status']}" for k, v in streams.items()))
        return {"streams": streams}

    try:
        return each_channel(args.channels, look)
    finally:
        rtsp.close()


# --- recordings -----------------------------------------------------------------------

STAMP = "%Y-%m-%dT%H:%M:%S"


def device_time(value):
    """Accept 2026-01-31T14:00, with seconds or a zone if wanted."""
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        raise argparse.ArgumentTypeError("use 2026-01-31T14:00 in the recorder's local time")


def wire_time(value):
    match = re.match(r"(\d{4})-?(\d\d)-?(\d\d)[T ](\d\d):?(\d\d):?(\d\d)", value or "")
    try:
        return datetime(*map(int, match.groups())) if match else None
    except ValueError:
        return None


def search(web, channel, start, end, limit, metadata="recordType.meta.std-cgi.com"):
    """Search one track. Times are what the recorder stores, whatever it means by Z."""
    identity, found, position, names = str(uuid.uuid4()).upper(), [], 0, ("trackIDList", "trackList")
    while len(found) < limit:
        def body(name):
            return (f'<?xml version="1.0" encoding="utf-8"?><CMSearchDescription><searchID>{identity}</searchID>'
                    f'<{name}><trackID>{channel * 100 + 1}</trackID></{name}><timeSpanList><timeSpan>'
                    f'<startTime>{start:{STAMP}}Z</startTime><endTime>{end:{STAMP}}Z</endTime></timeSpan></timeSpanList>'
                    f'<maxResults>{min(40, limit - len(found))}</maxResults>'
                    # The misspelling is part of the interface.
                    f'<searchResultPostion>{position}</searchResultPostion><metadataList><metadataDescriptor>//{metadata}'
                    '</metadataDescriptor></metadataList></CMSearchDescription>').encode()
        try:
            answer = web.ask("POST", "/ISAPI/ContentMgmt/search", body(names[0]))
        except Failure as exc:
            if len(names) == 1 or "HTTP 400" not in exc.detail:
                raise
            names = names[1:]
            answer = web.ask("POST", "/ISAPI/ContentMgmt/search", body(names[0]))
        root = parse_xml(answer)
        state = (next((i.text for i in items(root, "responseStatusStrg")), "") or "").strip().upper()
        if state not in {"OK", "MORE", "NO MATCHES"}:
            raise Failure("search-failed", state[:80] or "The answer has no status.")
        page = items(root, "searchMatchItem") or items(root, "matchElement")
        for item in page:
            uri = next((i.text for i in items(item, "playbackURI")), None)
            span = next(iter(items(item, "timeSpan")), None)
            kind = next((i.text for i in items(item, "metadataDescriptor")), None)
            found.append({"start": wire_time(text(span, "startTime")), "end": wire_time(text(span, "endTime")),
                          "uri": (uri or "").strip(), "type": (kind or "").rpartition("/")[2][:40] or None,
                          "codec": next((i.text for i in items(item, "codecType")), None)})
        position += len(page)
        if state != "MORE" or not page:
            return [f for f in found if f["start"] and f["end"]], False
    return [f for f in found if f["start"] and f["end"]], True


class Timeline:
    """Translate between the recorder's local time and the times in the search service.

    The interface writes a Z after every time, but many recorders mean local time by it.
    A recording that would lie in the future under one reading proves the other one.
    """

    def __init__(self, web, channel, wanted):
        notes = {}
        clock = read_clock(web, notes) or {}
        self.offset = clock.get("utc_offset_minutes")
        self.error = clock.get("clock_error_seconds") or 0
        self.base, self.proof = wanted, "chosen by --time-base"
        if wanted != "auto":
            if self.offset is None and wanted == "utc":
                raise Failure("no-time-zone", "The recorder did not report its UTC offset.")
            return
        self.base = "local"
        if self.offset is None:
            self.proof = "assumed, the recorder did not report its UTC offset"
        elif self.offset == 0:
            self.proof = "the recorder runs on UTC, so both readings agree"
        else:
            utc = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=self.error)
            here = utc + timedelta(minutes=self.offset)
            early, late = min(utc, here), max(utc, here)
            later, other = ("local", "utc") if self.offset > 0 else ("utc", "local")
            recent, _ = search(web, channel, early + timedelta(minutes=5), late, 1)
            if any(item["end"] > early + timedelta(minutes=5) for item in recent):
                self.base, self.proof = later, "proven by the newest recording"
            else:
                recent, _ = search(web, channel, early - timedelta(minutes=5), early, 1)
                if recent:
                    self.base, self.proof = other, "likely, from the newest recording"
                else:
                    self.proof = "assumed, no recent recording to compare with"

    def shift(self):
        return timedelta(minutes=self.offset or 0) if self.base == "utc" else timedelta(0)

    def local(self, value):
        if value.tzinfo:
            if self.offset is None:
                raise Failure("no-time-zone", "Give the time in the recorder's local time, without a zone.", 2)
            value = value.astimezone(timezone.utc).replace(tzinfo=None) + timedelta(minutes=self.offset)
        return value

    def facts(self):
        return {"times": "recorder local time", "time_base": self.base, "time_base_evidence": self.proof,
                "utc_offset_minutes": self.offset, "clock_error_seconds": self.error}


def uri_size(uri):
    try:
        return number(parse_qs(urlsplit(uri).query).get("size", [None])[0])
    except ValueError:
        return None


def find_recordings(args, web, channel, line):
    start, end = line.local(args.start), line.local(args.end)
    if not start < end:
        raise Failure("invalid-range", "--from must be before --to.", 2)
    shift = line.shift()
    found, more = search(web, channel, start - shift, end - shift, args.max_results)
    found = [{**f, "start": f["start"] + shift, "end": f["end"] + shift} for f in found]
    # Some models also return neighbours of the wanted range.
    found = [f for f in found if f["end"] > start and f["start"] < end]
    return sorted(found, key=lambda f: f["start"]), more, start, end


def cmd_recordings(args):
    _, _, _, web = session(args)
    line = None

    def look(channel):
        nonlocal line
        line = line or Timeline(web, channel, args.time_base)
        found, more, start, end = find_recordings(args, web, channel, line)
        gaps, reached, covered = [], start, timedelta(0)
        for item in found:
            if item["start"] - reached > timedelta(seconds=args.gap):
                gaps.append({"from": f"{reached:{STAMP}}", "to": f"{item['start']:{STAMP}}"})
            covered += max(timedelta(0), min(item["end"], end) - max(item["start"], reached))
            reached = max(reached, item["end"])
        if not more and end - reached > timedelta(seconds=args.gap):
            gaps.append({"from": f"{reached:{STAMP}}", "to": f"{end:{STAMP}}"})
        return {"count": len(found), "more_exist": more, "covered_seconds": round(covered.total_seconds()),
                "types": dict(Counter(f["type"] for f in found if f["type"])),
                "bytes": sum(uri_size(f["uri"]) or 0 for f in found), "gaps": gaps[:100],
                "segments": [{"start": f"{f['start']:{STAMP}}", "end": f"{f['end']:{STAMP}}", "type": f["type"],
                              "codec": f["codec"], "bytes": uri_size(f["uri"])} for f in found[:args.show]]}

    try:
        result = each_channel(args.channels, look)
    finally:
        web.close()
    return {**result, **(line.facts() if line else {})}


def container(head):
    if head[4:8] == b"ftyp":
        return "mp4", "mp4"
    if head[:4] in (b"\x00\x00\x01\xba", b"IMKH"):
        return "mpg", "mpeg-ps" if head[:1] == b"\x00" else "hikvision-ps"
    return "dat", "unknown"


def cmd_export(args):
    _, _, _, web = session(args)
    channel, files = args.channel, []
    try:
        line = Timeline(web, channel, args.time_base)
        found, more, _, _ = find_recordings(args, web, channel, line)
        if not found:
            raise Failure("no-recording", "No recording in that range. Check the clock and time_base in recordings.")
        if more:
            raise Failure("too-many", "Too many segments. Use a shorter range or raise --max-results.", 2)
        sizes, budget = [uri_size(f["uri"]) for f in found], int(args.max_gb * GB)
        plan = {"segments": len(found), "bytes": sum(s or 0 for s in sizes), "sizes_known": None not in sizes,
                "from": f"{found[0]['start']:{STAMP}}", "to": f"{max(f['end'] for f in found):{STAMP}}"}
        if args.dry_run:
            return {"ok": True, "downloaded": False, **plan, **line.facts()}
        if plan["bytes"] > budget:
            raise Failure("too-large", f"About {plan['bytes'] / GB:.1f} GB. Use a shorter range or raise --max-gb.", 2)
        folder, kept = output_folder(args)
        if shutil.disk_usage(folder).free < (plan["bytes"] or budget) + GB:
            raise Failure("disk-full", "Not enough free space for the export.", 2)
        methods, failed = ["POST", "GET"], None
        for index, (item, size) in enumerate(zip(found, sizes), 1):
            entry = {"start": f"{item['start']:{STAMP}}", "end": f"{item['end']:{STAMP}}"}
            body = ('<?xml version="1.0" encoding="utf-8"?><downloadRequest version="1.0" '
                    'xmlns="http://www.isapi.org/ver20/XMLSchema"><playbackURI>'
                    f'{escape(item["uri"])}</playbackURI></downloadRequest>').encode()
            state = {}

            def write(handle):
                while True:
                    state.update(size=0, head=b"", hash=hashlib.sha256())
                    handle.seek(0)
                    handle.truncate()

                    def sink(chunk):
                        state["head"] = state["head"] or chunk[:16]
                        state["size"] += len(chunk)
                        state["hash"].update(chunk)
                        handle.write(chunk)
                    try:
                        web.ask(methods[0], "/ISAPI/ContentMgmt/download", body, limit=budget, sink=sink)
                        break
                    except Failure as exc:
                        # Firmware differs in the method it expects for the same request.
                        if isinstance(exc, Rejected) or len(methods) == 1 or not re.match("HTTP 40[0345]", exc.detail):
                            raise
                        methods.pop(0)
                if not state["size"] or state["head"].lstrip()[:1] in (b"<", b"{"):
                    raise Failure("not-video", "The device answered with something other than video.")
                end, entry["container"] = container(state["head"])
                part = f"-{index}" if len(found) > 1 else ""
                return f"{args.label}-ch{channel:02d}-{item['start']:%Y%m%dT%H%M%S}{part}.{end}"
            try:
                path = save(folder, None, write)
                entry.update(file=str(path), bytes=state["size"], sha256=state["hash"].hexdigest())
                if size and size != state["size"]:
                    entry["note"] = f"The recorder announced {size} bytes. Play the end of the file."
                budget -= state["size"]
            except (OSError, http.client.HTTPException, Failure) as exc:
                entry["error"], entry["detail"] = describe(exc)
                failed = 3 if isinstance(exc, Rejected) else 1
            files.append(entry)
            if failed == 3 or entry.get("error") in {"too-large", "no-permission"}:
                break
        return {"ok": not failed, "exit": failed or 0, "downloaded": True, **plan, "files": files,
                "not_tried": len(found) - len(files), "delivery": GIVE_PATH, **kept, **line.facts()}
    finally:
        web.close()


# --- events and raw reads -------------------------------------------------------------

def cmd_events(args):
    """Listen to the alert stream for a while. Nothing is stored on either side."""
    _, _, _, web = session(args)
    seen, heartbeats, finish = {}, 0, time.monotonic() + args.seconds

    def handle(block):
        nonlocal heartbeats

        def field(*names):
            for name in names:
                match = re.search(rb"<%b>([^<]{0,100})<|\"%b\"\s*:\s*\"?([^\",}]{0,100})" % (name, name), block)
                if match:
                    return (match.group(1) or match.group(2) or b"").decode("utf-8", "replace").strip()
            return None
        kind, state = field(b"eventType"), field(b"eventState")
        if not kind:
            return
        if kind.lower() == "videoloss" and (state or "").lower() == "inactive":
            heartbeats += 1
            return
        key = (kind, state, field(b"dynChannelID", b"channelID"))
        entry = seen.setdefault(key, {"type": kind, "state": state, "channel": key[2], "count": 0,
                                      "first": field(b"dateTime")})
        entry["count"], entry["last"] = entry["count"] + 1, field(b"dateTime")

    def listen(response):
        waiting = b""
        while time.monotonic() < finish:
            raw = getattr(getattr(response.fp, "raw", None), "_sock", None)
            if raw is not None:
                raw.settimeout(max(0.1, finish - time.monotonic()))
            try:
                chunk = response.read1(65536)
            except socket.timeout:
                break
            if not chunk:
                return True
            waiting += chunk
            while True:
                match = re.search(rb"<EventNotificationAlert.*?</EventNotificationAlert>|\r?\n\{.*?\r?\n\}\s*\r?\n--",
                                  waiting, re.S)
                if not match:
                    break
                handle(match.group(0))
                waiting = waiting[match.end():]
            waiting = waiting[-1024 * 1024:]
        return False

    try:
        closed = web.ask("GET", "/ISAPI/Event/notification/alertStream", stream=listen)
    finally:
        web.close()
    return {"ok": True, "seconds": args.seconds, "closed_early": closed, "heartbeats": heartbeats, "events": list(seen.values())[:200]}


def isapi_path(value):
    if not re.fullmatch(r"/ISAPI(?:/[A-Za-z0-9_-]+)+(?:\?format=json)?", value):
        raise argparse.ArgumentTypeError("expected a path such as /ISAPI/System/deviceInfo")
    return value


def plain(element):
    """XML as nested values, with secrets and serial numbers hidden."""
    name = local(element)
    if SECRET.search(name) and (element.text or "").strip():
        return "[hidden]"
    if not len(element):
        value = (element.text or "").strip()[:500]
        return {"value": value, "options": element.get("opt")[:500]} if element.get("opt") else value
    result = {}
    for item in element:
        key, value = local(item), plain(item)
        if key in result:
            if not isinstance(result[key], list):
                result[key] = [result[key]]
            result[key].append(value)
        else:
            result[key] = value
    return result


def hide(value):
    if isinstance(value, dict):
        return {k: "[hidden]" if SECRET.search(k) and v and not isinstance(v, (dict, list)) else hide(v)
                for k, v in value.items()}
    return [hide(v) for v in value] if isinstance(value, list) else value


def cmd_get(args):
    if NO_READ.search(args.path):
        raise Failure("refused-path", "That address can return logins or keys. Use the web interface.", 2)
    _, _, _, web = session(args)
    try:
        data = web.ask("GET", args.path)
    finally:
        web.close()
    if data.lstrip()[:1] in (b"{", b"["):
        try:
            return {"ok": True, "path": args.path, "answer": hide(json.loads(data))}
        except ValueError:
            raise Failure("bad-answer", "The JSON answer is invalid.")
    root = parse_xml(data)
    return {"ok": True, "path": args.path, "answer": {local(root): plain(root)}}


# --- changes --------------------------------------------------------------------------

def confirmed(args, host, *facts):
    """The code covers the recorder, the action and the state seen by the plan. It lasts 30 to 60 minutes."""
    half_hour = int(time.time() // 1800)
    codes = [hashlib.sha256(json.dumps([args.command, host, moment, *facts]).encode()).hexdigest()[:12]
             for moment in (half_hour, half_hour - 1)]
    code = codes[0]
    if not args.confirm:
        return code, False
    if args.confirm not in codes:
        raise Failure("plan-changed", "The code expired or does not match this action and the current state. "
                      "Run it without --confirm, show the new plan and ask again.", 2)
    return code, True


def planned(code, **facts):
    return {"ok": True, "applied": False, **facts, "confirm": code,
            "next": "Show this plan to the user. Repeat with --confirm only after they agree."}


def put(web, path, body=None):
    """Send one change. After a lost answer the effect is unknown, so it is never repeated."""
    try:
        data = web.ask("PUT", path, body if body is not None else b"")
    except (OSError, http.client.HTTPException, Failure) as exc:
        if isinstance(exc, Failure) and exc.code not in {"timeout", "truncated"}:
            raise
        raise Failure("uncertain", f"No complete answer ({describe(exc)[0]}). Read the current state before "
                      "doing anything else.")
    status = re.search(rb"<statusCode>\s*(\d+)", data)
    if status and status.group(1) not in (b"1", b"7"):
        raise Failure("change-refused", refusal(data) or f"status {status.group(1).decode()}")
    return bool(status and status.group(1) == b"7") or b"rebootRequired" in data


def cmd_reboot(args):
    host, port, _, web = session(args)
    try:
        device = device_of(web.xml("/ISAPI/System/deviceInfo"))
        code, go = confirmed(args, f"{host}:{port}", device["model"])
        effect = "Restarts the recorder. Recording and live view stop for a few minutes."
        if not go:
            return planned(code, device=device, effect=effect)
        put(web, "/ISAPI/System/reboot")
    finally:
        web.close()
    return {"ok": True, "applied": True, "device": device, "verify": "Wait 3 minutes, then run health."}


def cmd_ptz_preset(args):
    host, port, _, web = session(args)
    notes = {}
    try:
        for root in ("/ISAPI/PTZCtrl/channels", "/ISAPI/ContentMgmt/PTZCtrlProxy/channels"):
            found = optional(web, f"{root}/{args.channel}/presets", notes)
            if found is not None:
                break
        else:
            raise Failure("no-ptz", "; ".join(notes.values())[:300])
        presets = {text(i, "id"): text(i, "presetName") for i in items(found, "PTZPreset")
                   if (text(i, "enabled") or "true").lower() == "true"}
        if args.preset is None:
            return {"ok": True, "applied": False, "channel": args.channel, "presets": presets}
        if str(args.preset) not in presets:
            raise Failure("no-preset", f"Channel {args.channel} has no enabled preset {args.preset}.", 2)
        code, go = confirmed(args, f"{host}:{port}", args.channel, args.preset, presets[str(args.preset)])
        facts = {"channel": args.channel, "preset": args.preset, "name": presets[str(args.preset)]}
        if not go:
            return planned(code, **facts, effect="Moves the camera. It stops watching the current direction.")
        put(web, f"{root}/{args.channel}/presets/{args.preset}/goto")
    finally:
        web.close()
    return {"ok": True, "applied": True, **facts, "verify": "Take a snapshot after a few seconds."}


def leaves(data):
    """Map each element path to its text and byte range, to edit XML without rewriting the rest."""
    parser, stack, found = expat.ParserCreate(), [], {}

    def start(name, _):
        if stack:
            stack[-1]["leaf"] = False
        stack.append({"name": name.rpartition(":")[2], "tag": parser.CurrentByteIndex, "leaf": True, "text": ""})

    def end(_):
        item = stack[-1]
        if item["leaf"] and len(stack) > 1:
            path, stop = "/".join(i["name"] for i in stack[1:]), parser.CurrentByteIndex
            found.setdefault(path, []).append((item["text"].strip(), item["tag"], stop))
        stack.pop()

    def characters(value):
        if stack:
            stack[-1]["text"] += value
    parser.StartElementHandler, parser.EndElementHandler = start, end
    parser.CharacterDataHandler = characters
    try:
        parser.Parse(data, True)
    except expat.ExpatError:
        raise Failure("not-isapi", "The device answered with something other than XML.")
    return found


def edit(data, fields):
    """Replace existing single values. Returns the new document and the old values."""
    found, before, changes = leaves(data), {}, []
    for path, value in fields.items():
        places = found.get(path, [])
        if len(places) != 1:
            raise Failure("no-such-field", f"{path} appears {len(places)} times. Read the address with get.", 2)
        old, tag, stop = places[0]
        opening = data.index(b">", tag) + 1
        new = escape(value).encode("utf-8")
        if data[tag:opening].endswith(b"/>"):
            name = re.match(rb"<([^\s/>]+)", data[tag:]).group(1)
            changes.append((tag, opening, data[tag:opening - 2].rstrip() + b">" + new + b"</" + name + b">"))
        else:
            changes.append((opening, stop, new))
        before[path] = old
    for begin, stop, new in sorted(changes, reverse=True):
        data = data[:begin] + new + data[stop:]
    return data, before


def cmd_set(args):
    if NO_WRITE.search(args.path) or NO_READ.search(args.path) or "?" in args.path:
        raise Failure("refused-path", "This helper does not change that. Use the recorder's own menus.", 2)
    fields = dict(args.field)
    if len(fields) != len(args.field):
        raise Failure("invalid-field", "A field was given twice.", 2)
    host, port, _, web = session(args)
    try:
        data = web.ask("GET", args.path)
        root = parse_xml(data)
        if data[:200].lower().find(b"encoding=") >= 0 and not re.search(rb"(?i)encoding=[\"']utf-?8", data[:200]):
            raise Failure("not-supported", "The settings are not in UTF-8.")
        if any(SECRET.search(local(item)) and "passw" in local(item).lower() for item in root.iter()):
            # Devices blank passwords when read. Writing the document back could erase them.
            raise Failure("has-password", "These settings contain a password field. Use the web interface.", 2)
        body, before = edit(data, fields)
        if before == fields:
            return {"ok": True, "applied": False, "path": args.path, "already": fields}
        stable = {p: [v[0] for v in values] for p, values in leaves(data).items()
                  if not re.search(r"(?i)localtime|uptime", p)}
        code, go = confirmed(args, f"{host}:{port}", args.path, fields, stable)
        if not go:
            return planned(code, path=args.path, before=before, after=fields)
        restart = put(web, args.path, body)
        now = leaves(web.ask("GET", args.path))
        actual = {path: now.get(path, [(None,)])[0][0] for path in fields}
    finally:
        web.close()
    result = {"ok": actual == fields, "applied": True, "path": args.path, "before": before, "actual": actual}
    if restart:
        result["restart_required"] = True
    if actual != fields:
        result["error"], result["detail"] = "not-verified", "The recorder kept a different value."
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


def bounded(kind, low, high):
    def check(value):
        try:
            result = kind(value)
        except ValueError:
            raise argparse.ArgumentTypeError("expected a number")
        if not low <= result <= high:
            raise argparse.ArgumentTypeError(f"goes from {low} to {high}")
        return result
    return check


def field(value):
    path, equals, new = value.partition("=")
    if not equals or not re.fullmatch(r"[A-Za-z0-9_]+(?:/[A-Za-z0-9_]+)*", path):
        raise argparse.ArgumentTypeError("expected NAME=VALUE or PARENT/NAME=VALUE")
    if SECRET.search(path.rpartition("/")[2]):
        raise argparse.ArgumentTypeError("secrets are changed only in the web interface")
    if len(new) > 256 or re.search(r"[\x00-\x1f\x7f]", new):
        raise argparse.ArgumentTypeError("the value is too long or has a control character")
    return path, new


def label(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", value):
        raise argparse.ArgumentTypeError("use letters, digits, - and _")
    return value


def build_parser():
    parser = argparse.ArgumentParser(description="Work with a Hikvision NVR or DVR.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--timeout", type=bounded(float, 1, 120), default=15.0, help="seconds per answer")
    common.add_argument("--https", action="store_true", help="use HTTPS for ISAPI")
    common.add_argument("--fingerprint", type=fingerprint, help="accept only this SHA-256 certificate")
    common.add_argument("--rtsp-port", type=port_number, default=554)
    common.add_argument("--allow-public", action="store_true", help="permit a login to a public address")
    files = argparse.ArgumentParser(add_help=False)
    files.add_argument("--output-dir", help="keep the files here, never cleaned. Without it they go to a "
                       "private folder that cleans itself")
    files.add_argument("--keep-hours", type=bounded(int, 1, 720), default=24, help="for the private folder")
    files.add_argument("--label", type=label, default="nvr", help="file name prefix")
    span = argparse.ArgumentParser(add_help=False)
    span.add_argument("--from", dest="start", type=device_time, required=True, help="recorder local time")
    span.add_argument("--to", dest="end", type=device_time, required=True)
    span.add_argument("--time-base", choices=("auto", "local", "utc"), default="auto",
                      help="what the recorder means by Z in recording times")
    span.add_argument("--max-results", type=bounded(int, 1, 5000), default=1000)
    change = argparse.ArgumentParser(add_help=False)
    change.add_argument("--confirm", help="code from the plan, after the user agreed")

    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, action, *parents, help):
        item = commands.add_parser(name, parents=[*parents], help=help)
        item.set_defaults(action=action)
        return item

    add("probe", cmd_probe, common, help="ports and services, sends no login")
    add("info", cmd_info, common, help="model, firmware, clock, load")
    health = add("health", cmd_health, common, help="clock, disks, cameras and recent recordings")
    health.add_argument("--hours", type=bounded(int, 0, 168), default=24, help="recordings to expect, 0 skips")
    add("channels", cmd_channels, common, help="names, addresses and online state")
    snapshot = add("snapshot", cmd_snapshot, common, files, help="save one JPEG per channel")
    snapshot.add_argument("--channels", type=channel_list, required=True, help="for example 1,3,5-8")
    snapshot.add_argument("--stream", choices=("main", "sub"), default="main")
    streams = add("streams", cmd_streams, common, help="check RTSP main and sub streams")
    streams.add_argument("--channels", type=channel_list, required=True)
    recordings = add("recordings", cmd_recordings, common, span, help="list recordings and gaps")
    recordings.add_argument("--channels", type=channel_list, required=True)
    recordings.add_argument("--gap", type=bounded(int, 1, 86400), default=10, help="seconds that count as a gap")
    recordings.add_argument("--show", type=bounded(int, 0, 1000), default=50, help="segments to list")
    export = add("export", cmd_export, common, files, span, help="download recordings")
    export.add_argument("--channel", type=bounded(int, 1, MAX_CHANNEL), required=True)
    export.add_argument("--max-gb", type=bounded(float, 0.01, 500), default=4.0)
    export.add_argument("--dry-run", action="store_true", help="show the size, download nothing")
    events = add("events", cmd_events, common, help="listen to live events for a while")
    events.add_argument("--seconds", type=bounded(int, 1, 600), default=30)
    get = add("get", cmd_get, common, help="read any other ISAPI address")
    get.add_argument("path", type=isapi_path)
    change_one = add("set", cmd_set, common, change, help="plan, then change existing values")
    change_one.add_argument("path", type=isapi_path)
    change_one.add_argument("--field", type=field, action="append", required=True, metavar="NAME=VALUE")
    preset = add("ptz-preset", cmd_ptz_preset, common, change, help="list presets, or plan and go to one")
    preset.add_argument("--channel", type=bounded(int, 1, MAX_CHANNEL), required=True)
    preset.add_argument("--preset", type=bounded(int, 1, 300))
    add("reboot", cmd_reboot, common, change, help="plan, then restart the recorder")
    cleanup = add("cleanup", cmd_cleanup, help="delete temporary files made by this helper")
    cleanup.add_argument("--keep-hours", type=bounded(int, 1, 720), default=24)
    cleanup.add_argument("--all", action="store_true", help="also those not expired yet")
    cleanup.add_argument("--dry-run", action="store_true")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "fingerprint", None) and not args.https:
        parser.error("--fingerprint needs --https")
    try:
        result = args.action(args)
    except (OSError, http.client.HTTPException, Failure) as exc:
        code, detail = describe(exc)
        result = {"ok": False, "error": code, "detail": detail, "exit": getattr(exc, "exit_code", 1)}
    code = result.pop("exit", 0 if result["ok"] else 1)
    print(json.dumps({"command": args.command, **result}, ensure_ascii=True, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
