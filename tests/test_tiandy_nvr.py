"""Tiandy helper against a simulated NVR on loopback. No real device is contacted."""

import base64
import hashlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/tiandy-nvr/scripts/tiandy.py"
SPEC = importlib.util.spec_from_file_location("tiandy_nvr", SCRIPT)
tiandy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tiandy)
USER, PASSWORD = "viewer", 'synthetic "päss:/@'
JPEG = (b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x0b\x08\x04\x38\x07\x80\x01\x01\x11\x00"
        b"\xff\xda\x00\x02" + b"pixels" * 300 + b"\xff\xd9")
SDP = b"v=0\r\nm=video 0 RTP/AVP 96\r\na=rtpmap:96 H265/90000\r\na=framerate:25\r\n"


def digest_ok(header, method, password=PASSWORD):
    p = {k: a or b for k, a, b in re.findall(r'(\w+)=(?:"((?:[^"\\]|\\.)*)"|([^\s,]+))', header)}

    def h(text):
        return hashlib.md5(text.encode()).hexdigest()
    ha1, ha2 = h(f"{USER}:{p['realm']}:{password}"), h(f"{method}:{p['uri']}")
    middle = f"{p['nonce']}:{p['nc']}:{p['cnonce']}:{p['qop']}" if "qop" in p else p["nonce"]
    return p["username"] == USER and p["response"] == h(f"{ha1}:{middle}:{ha2}")


class Nvr(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, status, body=b"", kind="image/jpeg", extra=(), length=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body) if length is None else length))
        for name, value in extra:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        srv, header = self.server, self.headers.get("Authorization")
        if srv.mode == "open":
            return True
        if header:
            srv.logins.append(header)
            if srv.mode in {"basic", "silent"}:
                good = header == "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
            else:
                good = f'nonce="{srv.nonce}"' in header and digest_ok(header, self.command)
                if good and srv.mode == "one-time":
                    srv.nonce += "x"
            if good and not srv.refuse:
                return True
        challenge = {"basic": 'Basic realm="NVR"', "silent": None}.get(
            srv.mode, f'Digest realm="NVR", nonce="{srv.nonce}", qop="auth", algorithm=MD5')
        self.reply(401, b"no", "text/plain", [("WWW-Authenticate", challenge)] if challenge else [])
        return False

    def do_GET(self):
        self.server.paths.append(self.path)
        if self.path == "/":
            return self.reply(200, b"<html>", "text/html")
        if not self.allowed():
            return
        channel = int(re.fullmatch(r"/CGI/Image/Channels/(\d+)/Shoot", self.path).group(1))
        if channel == 2:
            return self.reply(404)
        if channel == 3:
            return self.reply(200, b"<html>offline</html>")
        if channel == 4:
            return self.reply(200, JPEG[:-200])
        if channel == 5:
            return self.reply(302, extra=[("Location", "http://192.0.2.99/")])
        if channel == 6:
            self.close_connection = True
            return self.reply(200, JPEG, length=len(JPEG) + 50)
        self.reply(200, JPEG)

    def do_POST(self):
        srv = self.server
        body = self.rfile.read(int(self.headers["Content-Length"])).decode()
        name = re.search(r"<s:Body><(?:\w+:)?(\w+)", body).group(1)
        srv.calls.append((name, body))

        def soap(inner):
            text = (f'<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" xmlns:t="urn:x">'
                    f"<s:Body>{inner}</s:Body></s:Envelope>")
            self.reply(200, text.encode(), "text/xml")

        def fault(text):
            soap(f"<s:Fault><s:Subcode>{text}</s:Subcode></s:Fault>")
        if name == "GetSystemDateAndTime":
            now = time.gmtime(time.time() + srv.clock)
            return soap(f"<t:DateTimeType>{srv.clock_mode}</t:DateTimeType><t:TimeZone><t:TZ>EET-2</t:TZ></t:TimeZone>"
                        "<t:UTCDateTime><t:Time><t:Hour>%d</t:Hour><t:Minute>%d</t:Minute><t:Second>%d"
                        "</t:Second></t:Time><t:Date><t:Year>%d</t:Year><t:Month>%d</t:Month><t:Day>%d"
                        "</t:Day></t:Date></t:UTCDateTime>" % (now[3], now[4], now[5], now[0], now[1], now[2]))
        part = {k: re.search(rf"<\w+:{k}[^>]*>([^<]*)<", body).group(1)
                for k in ("Password", "Nonce", "Created")}
        good = base64.b64encode(hashlib.sha1(base64.b64decode(part["Nonce"]) + part["Created"].encode()
                                             + PASSWORD.encode()).digest()).decode()
        if srv.refuse == "http":
            return self.reply(401, b"", "text/plain")
        if part["Password"] != good or srv.refuse:
            return fault("ter:NotAuthorized")
        srv.stamps.append(part["Created"])
        if name in srv.forbidden:
            return fault("ter:NotAuthorized")
        # A hostile or misconfigured address must not receive the login.
        base = f"http://192.0.2.99:{srv.server_address[1]}/onvif/"
        spaces = {"media": "ver10/media/wsdl", "media2": "ver20/media/wsdl", "events": "ver10/events/wsdl",
                  "ptz": "ver20/ptz/wsdl", "search": "ver10/search/wsdl", "replay": "ver10/replay/wsdl"}
        if name == "GetServices":
            if srv.old:
                return fault("ter:ActionNotSupported")
            return soap("".join(f"<t:Service><t:Namespace>http://www.onvif.org/{spaces[k]}</t:Namespace>"
                                f"<t:XAddr>{base}{k}</t:XAddr></t:Service>" for k in srv.services))
        if name == "GetCapabilities":
            return soap(f"<t:Capabilities><t:Media><t:XAddr>{base}media</t:XAddr></t:Media></t:Capabilities>")
        if name == "GetDeviceInformation":
            return soap("<t:Manufacturer>Tiandy</t:Manufacturer><t:Model>TC-TEST</t:Model>"
                        "<t:FirmwareVersion>V1</t:FirmwareVersion><t:SerialNumber>PRIVATE-SN</t:SerialNumber>")
        size = "<t:Resolution><t:Width>1920</t:Width><t:Height>1080</t:Height></t:Resolution>"
        if name == "GetProfiles" and "ver20/media" in body:
            return soap('<t:Profiles token="p2"><t:Name>main</t:Name><t:Configurations><t:VideoEncoder>'
                        f"<t:Encoding>H265</t:Encoding>{size}</t:VideoEncoder><t:PTZ/></t:Configurations></t:Profiles>")
        if name == "GetProfiles":
            return soap('<t:Profiles token="p1"><t:Name>main</t:Name><t:VideoEncoderConfiguration>'
                        f"<t:Encoding>H264</t:Encoding>{size}</t:VideoEncoderConfiguration></t:Profiles>")
        if name == "GetStreamUri":
            return soap("<t:Uri>rtsp://a:b@192.0.2.10:554/1/1</t:Uri>")
        if name == "FindRecordings":
            return soap("<t:SearchToken>s1</t:SearchToken>")
        if name == "GetRecordingSearchResults":
            state = "Searching" if srv.pages else "Completed"
            srv.pages = max(0, srv.pages - 1)
            return soap(f"<t:ResultList><t:SearchState>{state}</t:SearchState><t:RecordingInformation>"
                        f"<t:RecordingToken>rec{srv.pages}</t:RecordingToken><t:Source><t:Name>Gate</t:Name></t:Source>"
                        "<t:EarliestRecording>2026-01-01T00:00:00Z</t:EarliestRecording>"
                        "<t:LatestRecording>2026-01-31T15:00:00.5Z</t:LatestRecording><t:Track><t:TrackToken>v</t:TrackToken>"
                        "<t:TrackType>Video</t:TrackType></t:Track><t:Track><t:TrackToken>a</t:TrackToken>"
                        "<t:TrackType>Audio</t:TrackType></t:Track></t:RecordingInformation></t:ResultList>")
        if name == "FindEvents":
            return soap("<t:SearchToken>s2</t:SearchToken>")
        if name == "GetEventSearchResults":
            return soap("<t:ResultList><t:SearchState>Completed</t:SearchState>" + "".join(
                f'<t:Result><t:RecordingToken>rec0</t:RecordingToken><t:TrackToken>{track}</t:TrackToken>'
                f'<t:Time>2026-01-31T{when}Z</t:Time><t:Event><t:SimpleItem Name="IsDataPresent" Value="{value}"/>'
                "</t:Event></t:Result>" for track, when, value in srv.history) + "</t:ResultList>")
        if name == "GetReplayUri":
            return soap(f"<t:Uri>rtsp://192.0.2.99:{srv.rtsp_port}/replay?rec=rec0</t:Uri>")
        if name == "CreatePullPointSubscription":
            return soap(f"<t:SubscriptionReference><t:Address>{base}sub/7</t:Address><t:ReferenceParameters>"
                        "<t:Id>77</t:Id></t:ReferenceParameters></t:SubscriptionReference>")
        if name == "PullMessages":
            time.sleep(0.3)
            return soap("<t:NotificationMessage><t:Topic>tns1:VideoSource/MotionAlarm</t:Topic><t:Message>"
                        '<t:Message UtcTime="2026-01-31T14:00:00Z" PropertyOperation="Changed"><t:Source>'
                        '<t:SimpleItem Name="Source" Value="3"/></t:Source><t:Data><t:SimpleItem Name="State" '
                        'Value="true"/></t:Data></t:Message></t:Message></t:NotificationMessage>')
        if name == "GetPresets":
            return soap('<t:Preset token="1"><t:Name>Gate</t:Name></t:Preset>')
        if name == "SetSystemDateAndTime":
            srv.clock = 0
        if name == "ContinuousMove" and srv.move_fails:
            return self.reply(500, b"broken", "text/plain")
        soap("<t:Done/>")


def rtp(number, clock, payload, marker=False, when=None, last=False, kind=96):
    head = struct.pack(">BBHII", 0x90 if when else 0x80, kind | (0x80 if marker else 0), number & 0xFFFF,
                       clock & 0xFFFFFFFF, 7)
    if when:
        head += struct.pack(">HHIIBBH", 0xABAC, 3, int(when) + 2208988800, int(when % 1 * 2 ** 32),
                            0x10 if last else 0, 0, 0)
    return head + payload


def packetize(codec, pictures, start, fps, size=900, timed=True):
    """Turn pictures, each a list of units, into timed RTP packets with fragments."""
    packets, number = [], 65530
    for index, units in enumerate(pictures):
        clock, when = 0xFFFFF000 + index * 90000 // fps, start + index / fps if timed else None
        parts = []
        for unit in units:
            if len(unit) <= size:
                parts.append(unit)
                continue
            head = 2 if codec == "H265" else 1
            chunks = [unit[head:][i:i + size] for i in range(0, len(unit) - head, size)]
            for i, chunk in enumerate(chunks):
                flags = (0x80 if i == 0 else 0) | (0x40 if i == len(chunks) - 1 else 0)
                if codec == "H265":
                    prefix = bytes([unit[0] & 0x81 | 49 << 1, unit[1], flags | unit[0] >> 1 & 63])
                else:
                    prefix = bytes([unit[0] & 0xE0 | 28, flags | unit[0] & 31])
                parts.append(prefix + chunk)
        for i, part in enumerate(parts):
            packets.append((when, rtp(number, clock, part, i == len(parts) - 1, when if i == 0 else None)))
            number += 1
    return packets


class RtspHandler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            self.serve()
        except ConnectionError:
            pass  # The helper may leave as soon as it has what it needs.

    def serve(self):
        srv = self.server
        while True:
            lines = []
            while (line := self.rfile.readline().decode().strip()):
                lines.append(line)
            if not lines:
                return
            srv.requests.append(lines)
            method, url, _ = lines[0].split(" ")
            header = next((x.partition(": ")[2] for x in lines if x.startswith("Authorization")), "")
            status, body, extra, after = 200, b"", "", []
            if method != "OPTIONS":
                if not header or not digest_ok(header, method) or srv.refuse:
                    status, extra = 401, 'WWW-Authenticate: Digest realm="r", nonce="n1"\r\n'
                elif method == "DESCRIBE":
                    if "/replay" in url:
                        body = (f"v=0\r\nm=audio 0 RTP/AVP 8\r\na=control:track0\r\nm=video 0 RTP/AVP 96\r\n"
                                f"a=rtpmap:96 {srv.codec}/90000\r\n{srv.sets}a=control:track1\r\n").encode()
                    elif url.endswith(("/1/1", "/1/2", "/7/2")):
                        body = SDP
                    else:
                        status = 404
                elif "Require: onvif-replay" not in lines and method != "TEARDOWN":
                    status = 551
                elif method == "SETUP":
                    extra = "Session: abc;timeout=60\r\nTransport: RTP/AVP/TCP;unicast;interleaved=0-1\r\n"
                elif method == "PLAY":
                    after = srv.packets
            self.wfile.write(f"RTSP/1.0 {status} X\r\n{extra}Content-Length: {len(body)}\r\n\r\n".encode() + body)
            for _, packet in after:
                self.wfile.write(b"$\0" + struct.pack(">H", len(packet)) + packet)
            if method == "PLAY" and srv.bye:
                self.wfile.write(b"$\1\0\x08\x80\xcb\0\1\0\0\0\7")


def read_ts(data):
    """Independent reader: returns the elementary stream and picture times."""
    counters, stream, times = {}, b"", []
    for at in range(0, len(data), 188):
        packet = data[at:at + 188]
        assert packet[0] == 0x47 and len(packet) == 188
        pid, control = struct.unpack(">H", packet[1:3])[0] & 0x1FFF, packet[3]
        assert counters.get(pid, control & 15) == control & 15
        counters[pid] = (control + 1) & 15
        payload = packet[5 + packet[4]:] if control & 0x20 else packet[4:]
        if pid == 0x100:
            if packet[1] & 0x40:
                p = payload[9:14]
                times.append((p[0] >> 1 & 7) << 30 | p[1] << 22 | (p[2] >> 1) << 15 | p[3] << 7 | p[4] >> 1)
                payload = payload[14:]
            stream += payload
    return stream, times


class TiandyTests(unittest.TestCase):
    def setUp(self):
        self.web = ThreadingHTTPServer(("127.0.0.1", 0), Nvr)
        self.rtsp = socketserver.ThreadingTCPServer(("127.0.0.1", 0), RtspHandler)
        self.rtsp.daemon_threads = True
        self.web.mode, self.web.nonce, self.web.refuse, self.rtsp.refuse = "digest", "n0", False, False
        self.web.logins, self.web.paths, self.web.stamps, self.rtsp.requests = [], [], [], []
        self.web.calls, self.web.old, self.web.clock, self.web.clock_mode = [], False, 7200, "Manual"
        self.web.services, self.web.forbidden = ["media"], set()
        self.web.pages, self.web.history, self.web.move_fails = 0, [], False
        self.web.rtsp_port = self.rtsp.server_address[1]
        self.rtsp.codec, self.rtsp.sets, self.rtsp.packets, self.rtsp.bye = "H264", "", [], True
        for server in (self.web, self.rtsp):
            threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.cache = self.home / ".ai-skills-cache/tiandy-nvr"

    def run_cli(self, *args, code=0, **env):
        environment = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
                       "NVR_HOST": "127.0.0.1", "NVR_PORT": str(self.web.server_address[1]),
                       "NVR_USER": USER, "NVR_PASSWORD": PASSWORD, "PYTHONIOENCODING": "utf-8", **env}
        proc = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *args], text=True,
                              encoding="utf-8", capture_output=True, timeout=30, env=environment)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertNotIn(PASSWORD, proc.stdout + proc.stderr)
        self.assertNotIn(json.dumps(PASSWORD)[1:-1], proc.stdout)
        return json.loads(proc.stdout) if proc.stdout else proc.stderr

    def rtsp_port(self):
        return str(self.rtsp.server_address[1])

    def test_snapshot_with_each_login_type(self):
        for mode, login in [("digest", "digest"), ("one-time", "digest"), ("basic", "basic"),
                            ("silent", "basic"), ("open", "none")]:
            with self.subTest(mode=mode):
                self.web.mode = mode
                result = self.run_cli("snapshot", "--channels", "1,7-8", "--label", mode)
                self.assertEqual(result["login"], login)
                self.assertEqual("warning" in result, mode == "open")
                self.assertIn("this conversation", result["delivery"])
                for entry in result["channels"]:
                    self.assertEqual((entry["width"], entry["height"]), (1920, 1080))
                    self.assertEqual(Path(entry["file"]).read_bytes(), JPEG)
                    self.assertTrue(entry["markdown"].startswith(f"![Camera {entry['channel']}]("))
                    self.assertIn(Path(entry["file"]).name, entry["markdown"])

    def test_picture_markdown_survives_every_path(self):
        for path, expected in [
            ("C:\\Users\\me\\.ai-skills-cache\\a.jpg", "C:/Users/me/.ai-skills-cache/a.jpg"),
            ("E:\\soft work\\poză (1).jpg", "E:/soft%20work/poz%C4%83%20%281%29.jpg"),
            ("/home/me/.ai-skills-cache/a.jpg", "/home/me/.ai-skills-cache/a.jpg"),
        ]:
            with self.subTest(path=path):
                self.assertEqual(tiandy.picture_markdown(path, 3), f"![Camera 3]({expected})")

    def test_basic_is_not_sent_when_digest_is_offered(self):
        self.run_cli("snapshot", "--channels", "1")
        self.assertTrue(self.web.logins)
        self.assertTrue(all(x.startswith("Digest ") for x in self.web.logins))

    def test_bad_answers_leave_no_file(self):
        result = self.run_cli("snapshot", "--channels", "1-6", code=1)
        self.assertEqual([x.get("error") for x in result["channels"]],
                         [None, "not-found", "not-a-jpeg", "truncated", "redirected", "truncated"])
        self.assertEqual(len(list(self.cache.iterdir())), 1)

    def test_one_wrong_login_stops_everything(self):
        self.web.refuse = self.rtsp.refuse = True
        for mode in ("digest", "basic"):
            self.web.mode, self.web.logins = mode, []
            result = self.run_cli("snapshot", "--channels", "1-4", code=3)
            self.assertEqual(result["channels"][0]["error"], "login-rejected")
            self.assertEqual(result["not_tried"], [2, 3, 4])
            self.assertEqual(len(self.web.logins), 1)
        result = self.run_cli("streams", "--channels", "1,2", "--rtsp-port", self.rtsp_port(), code=3)
        sent = [r for r in self.rtsp.requests if any(x.startswith("Authorization") for x in r)]
        self.assertEqual((len(sent), result["not_tried"]), (1, [2]))
        self.web.mode = "digest"
        self.assertEqual(self.run_cli("onvif", code=3)["error"], "login-rejected")

    def test_streams_report_codec_and_missing_channels(self):
        result = self.run_cli("streams", "--channels", "1,2,7", "--rtsp-port", self.rtsp_port(), code=1)
        one, two, seven = result["channels"]
        self.assertEqual(one["streams"]["main"]["tracks"], [{"kind": "video", "codec": "H265", "fps": "25"}])
        self.assertTrue(one["streams"]["sub"]["url"].endswith("/1/2"))
        self.assertEqual(two["error"], "no-stream")
        self.assertEqual([seven["streams"][k]["status"] for k in ("main", "sub")], [404, 200])

    def test_onvif_uses_device_time_and_only_the_configured_host(self):
        result = self.run_cli("onvif")
        self.assertAlmostEqual(result["clock_offset_seconds"], 7200, delta=5)
        self.assertEqual(result["device"]["model"], "TC-TEST")
        self.assertEqual(result["profiles"][0]["url"], "rtsp://192.0.2.10:554/1/1")
        self.assertNotIn("PRIVATE-SN", json.dumps(result))
        self.assertEqual(len(self.web.stamps), 4)
        self.assertEqual(result["can"], {"live": True, "events": False, "ptz": False, "recordings": False})

    def test_onvif_with_old_and_new_services(self):
        self.web.old = True
        self.assertEqual(self.run_cli("onvif")["profiles"][0]["codec"], "H264")
        self.web.old, self.web.services = False, ["media", "media2", "ptz", "search", "replay"]
        result = self.run_cli("onvif")
        self.assertEqual((result["profiles"][0]["codec"], result["profiles"][0]["ptz"]), ("H265", True))
        self.assertTrue(result["can"]["recordings"])

    def test_onvif_never_sends_the_password_in_clear(self):
        self.web.refuse = "http"
        self.assertEqual(self.run_cli("onvif", code=3)["error"], "login-rejected")
        self.assertEqual(self.web.logins, [])

    def test_missing_right_is_not_a_wrong_password(self):
        self.web.services, self.web.forbidden = ["ptz"], {"SystemReboot", "GetPresets"}
        self.assertEqual(self.run_cli("ptz", "presets", "--profile", "p1", code=1)["error"], "no-permission")
        self.assertEqual(self.run_cli("reboot", "--approved", code=1)["error"], "no-permission")

    def test_recordings_report_gaps(self):
        self.web.services, self.web.pages = ["search", "replay"], 0
        self.web.history = [("v", "13:00:00", "true"), ("a", "14:05:00", "false"), ("v", "14:10:00", "false"),
                            ("v", "14:30:00", "true")]
        result = self.run_cli("recordings", "--from", "2026-01-31T14:00Z", "--to", "2026-01-31T16:00:00+01:00")
        line = result["recordings"][0]["timeline"]
        self.assertEqual([(x["from"][11:16], x["to"][11:16]) for x in line["covered"]],
                         [("14:00", "14:10"), ("14:30", "15:00")])
        self.assertEqual(line["gaps"][0]["seconds"], 1200)
        self.assertEqual(line["covered_percent"], 66.7)
        self.assertIn("clock_warning", result)
        self.assertEqual([n for n, _ in self.web.calls].count("EndSearch"), 2)
        self.web.history = []
        line = self.run_cli("recordings", "--from", "2026-01-31T14:00Z",
                            "--to", "2026-01-31T15:00Z")["recordings"][0]["timeline"]
        self.assertIsNone(line["covered"])

    def test_recordings_read_every_page(self):
        self.web.services, self.web.pages = ["search"], 3
        self.assertEqual(len(self.run_cli("recordings")["recordings"]), 4)

    def test_recordings_without_profile_g(self):
        result = self.run_cli("recordings", code=1)
        self.assertEqual(result["error"], "not-supported")
        self.assertIn("Profile G", result["detail"])

    def pictures(self, codec, count=30):
        """Synthetic units. The first picture is not a key picture and must be skipped."""
        if codec == "H265":
            sets, key, other = [b"\x40\1v", b"\x42\1s", b"\x44\1p"], b"\x26\1", b"\2\1"
        else:
            sets, key, other = [b"\x67s", b"\x68p"], b"\x65", b"\x41"
        return [[other + b"skipped"]] + [
            [*sets, key + bytes([n]) * 3000] if n % 10 == 0 else [other + bytes([n + 1]) * (100 + n)]
            for n in range(count)]

    def fetch(self, *extra, code=0, start="2026-01-31T14:00:00Z", end="2026-01-31T14:00:03Z"):
        self.web.services = ["search", "replay"]
        return self.run_cli("download", "--recording", "rec0", "--from", start, "--to", end,
                            "--output-dir", str(self.home / "dovezi"), *extra, code=code)

    def test_download_keeps_every_picture_and_its_time(self):
        begin = datetime(2026, 1, 31, 14, tzinfo=timezone.utc).timestamp()
        for codec in ("H264", "H265"):
            with self.subTest(codec=codec):
                pictures = self.pictures(codec)
                self.rtsp.codec, self.rtsp.packets = codec, packetize(codec, pictures, begin - 0.1, 10)
                result = self.fetch()
                self.assertTrue(result["complete"])
                self.assertEqual((result["frames"], result["codec"], result["lost_packets"]), (30, codec, 0))
                data = Path(result["file"]).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), result["sha256"])
                stream, times = read_ts(data)
                units = [u for u in stream.split(b"\0\0\0\1")[1:] if u not in (b"\x09\xf0", b"\x46\1\x50")]
                self.assertEqual(units, [u for picture in pictures[1:] for u in picture])
                self.assertTrue(all(abs(b - a - 9000) <= 1 for a, b in zip(times, times[1:])))
        play = next(r for r in self.rtsp.requests if r[0].startswith("PLAY"))
        self.assertIn("Range: clock=20260131T140000Z-20260131T140003Z", play)
        self.assertTrue(any(r[0].startswith("TEARDOWN") for r in self.rtsp.requests))
        self.assertEqual(len(list((self.home / "dovezi").iterdir())), 2)

    def test_download_stops_at_the_end_and_admits_missing_footage(self):
        begin = datetime(2026, 1, 31, 14, tzinfo=timezone.utc).timestamp()
        pictures = self.pictures("H264", 60)
        self.rtsp.packets = packetize("H264", pictures, begin - 0.1, 10)
        result = self.fetch()
        self.assertEqual((result["stopped"], result["frames"]), ("reached-end", 31))
        early = [p for p in self.rtsp.packets if p[0] and p[0] < begin + 1]
        self.rtsp.packets = early
        result = self.fetch(code=1, end="2026-01-31T14:00:30Z")
        self.assertFalse(result["complete"])
        self.assertTrue(Path(result["file"]).exists())
        # A hole in the middle: the first 10 pictures, then a jump of 20 seconds.
        self.rtsp.packets = early + packetize("H264", pictures[1:11], begin + 21, 10)
        result = self.fetch(code=1, end="2026-01-31T14:00:22Z")
        self.assertEqual(result["gaps"][0]["seconds"], 20)
        self.assertGreater(result["lost_packets"], 0)

    def test_download_without_times_or_video(self):
        self.rtsp.packets = packetize("H264", self.pictures("H264"), 0, 10, timed=False)
        result = self.fetch(code=1)
        self.assertIsNone(result["received"])
        self.assertIn("note", result)
        self.rtsp.bye = False
        self.assertEqual(self.fetch("--timeout", "1", code=1)["stopped"], "stalled")
        self.rtsp.packets, self.rtsp.bye = [], True
        before = set((self.home / "dovezi").iterdir())
        self.assertEqual(self.fetch(code=1)["error"], "no-footage")
        self.assertEqual(set((self.home / "dovezi").iterdir()), before)
        self.rtsp.codec = "JPEG"
        self.assertEqual(self.fetch(code=1)["error"], "unsupported-video")
        self.assertEqual(self.fetch(code=2, end="2026-01-31T17:00:00Z")["error"], "too-long")

    def test_download_survives_damaged_packets(self):
        packets = packetize("H264", self.pictures("H264"), datetime(
            2026, 1, 31, 14, tzinfo=timezone.utc).timestamp(), 10)
        junk = [(None, x) for x in (b"", b"\x80", b"\xbf" + b"\xff" * 40, rtp(1, 1, b"\x7c\x01x"),
                                   rtp(2, 1, b"\x78\xff\xffx"), rtp(3, 1, b""))]
        self.rtsp.packets = junk + packets
        self.assertGreater(self.fetch(code=1)["frames"], 0)

    def test_events(self):
        self.web.services = ["events"]
        result = self.run_cli("events", "--seconds", "1")
        self.assertEqual(result["events"][0]["topic"], "tns1:VideoSource/MotionAlarm")
        self.assertEqual((result["events"][0]["source"], result["events"][0]["data"]),
                         ({"Source": "3"}, {"State": "true"}))
        name, body = self.web.calls[-1]
        self.assertEqual(name, "Unsubscribe")
        self.assertIn(">77<", body)

    def test_changes_need_approval_before_anything_is_sent(self):
        self.web.services = ["ptz"]
        for args in (["ptz", "goto", "--profile", "p1", "--preset", "1"],
                     ["ptz", "move", "--profile", "p1", "--pan", "0.5"], ["reboot"], ["set-time"]):
            with self.subTest(args=args):
                result = self.run_cli(*args, code=2)
                self.assertEqual(result["error"], "needs-approval")
        self.assertLessEqual({n for n, _ in self.web.calls}, {"GetSystemDateAndTime"})

    def test_movement_always_stops(self):
        self.web.services = ["ptz"]
        self.run_cli("ptz", "move", "--profile", "p1", "--pan", "-0.5", "--seconds", "0.1", "--approved")
        self.assertEqual([n for n, _ in self.web.calls][-2:], ["ContinuousMove", "Stop"])
        self.assertIn('x="-0.500"', self.web.calls[-2][1])
        self.web.move_fails = True
        self.run_cli("ptz", "move", "--profile", "p1", "--zoom", "1", "--seconds", "0.1", "--approved", code=1)
        self.assertEqual(self.web.calls[-1][0], "Stop")
        self.assertEqual(self.run_cli("ptz", "presets", "--profile", "p1")["presets"], [{"token": "1", "name": "Gate"}])

    def test_set_time_and_reboot(self):
        self.web.clock_mode = "NTP"
        self.assertEqual(self.run_cli("set-time", "--approved", code=2)["error"], "uses-ntp")
        self.web.clock_mode = "Manual"
        result = self.run_cli("set-time", "--approved")
        self.assertAlmostEqual(result["before"]["clock_offset_seconds"], 7200, delta=5)
        self.assertIn(">EET-2<", next(b for n, b in self.web.calls if n == "SetSystemDateAndTime"))
        self.run_cli("reboot", "--approved")
        self.assertEqual([n for n, _ in self.web.calls].count("SystemReboot"), 1)

    def test_health(self):
        self.web.clock = 0
        rtsp = ("--rtsp-port", self.rtsp_port())
        result = self.run_cli("health", "--channels", "1", "--gap", "0", *rtsp)
        self.assertEqual((result["ok"], result["pictures_ok"], result["streams_ok"]), (True, 1, 1))
        # The simulated camera always sends the same bytes, which is what a frozen one does.
        self.web.clock = 7200
        result = self.run_cli("health", "--channels", "1,2", "--gap", "0.1", *rtsp, code=1)
        self.assertEqual([(x.get("channel"), x["check"]) for x in result["problems"]],
                         [(2, "picture"), (1, "frozen"), (2, "stream"), (None, "clock")])
        self.web.refuse = True
        self.web.logins = []
        self.run_cli("health", "--channels", "1-9", *rtsp, code=3)
        self.assertEqual(len(self.web.logins), 1)

    def test_discover(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("127.0.0.1", 0))
            sock.settimeout(10)

            def answer():
                for _ in range(2):
                    data, sender = sock.recvfrom(65535)
                    self.assertIn(b"NetworkVideoTransmitter", data)
                    sock.sendto(b"not xml", sender)
                    sock.sendto(b"<E><ProbeMatch><Scopes>onvif://www.onvif.org/name/Tiandy%20NVR "
                                b"onvif://www.onvif.org/hardware/TC-TEST</Scopes><XAddrs>http://192.0.2.20/onvif/"
                                b"device_service</XAddrs></ProbeMatch></E>", sender)
            worker = threading.Thread(target=answer)
            worker.start()
            result = self.run_cli("discover", "--target", f"127.0.0.1:{sock.getsockname()[1]}", "--seconds", "1",
                                  NVR_HOST="", NVR_PASSWORD="", NVR_USER="")
            worker.join()
        self.assertEqual([(d["name"], d["hardware"]) for d in result["devices"]], [("Tiandy NVR", "TC-TEST")])

    def test_probe_needs_and_sends_no_login(self):
        result = self.run_cli("probe", "--rtsp-port", self.rtsp_port(), NVR_USER="", NVR_PASSWORD="")
        self.assertEqual(result["web"]["status"], 200)
        self.assertEqual(result["rtsp"]["status"], 200)
        self.assertEqual((self.web.logins, self.web.paths), ([], ["/"]))

    def test_invalid_input_is_refused_before_connecting(self):
        for env in ({"NVR_HOST": "http://192.0.2.1"}, {"NVR_HOST": "a/b"}, {"NVR_HOST": ""},
                    {"NVR_PORT": "0"}, {"NVR_PORT": "x"}, {"NVR_PASSWORD": ""}, {"NVR_USER": "a\nb"},
                    {"NVR_HOST": "8.8.8.8"}):
            with self.subTest(env=env):
                self.run_cli("snapshot", "--channels", "1", code=2, **env)
        for channels in ("0", "321", "5-2", "x", ""):
            self.run_cli("snapshot", "--channels", channels, code=2)
        self.run_cli("snapshot", "--channels", "1", "--label", "../x", code=2)
        self.assertEqual(self.web.paths, [])

    def seed(self, folder, name, hours):
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name
        path.write_bytes(b"x")
        os.utime(path, (time.time() - hours * 3600,) * 2)
        return path

    def test_cleanup_deletes_only_its_own_expired_files(self):
        old = self.seed(self.cache, "nvr-ch01-20200101T000000Z.jpg", 30)
        leftover = self.seed(self.cache, ".tiandy-abc_1.tmp", 2)
        fresh = self.seed(self.cache, "nvr-ch01-20200102T000000Z.jpg", 3)
        foreign = self.seed(self.cache, "holiday.jpg", 900)
        self.assertEqual(self.run_cli("cleanup", "--dry-run")["would_delete"], 2)
        self.assertTrue(old.exists())
        result = self.run_cli("snapshot", "--channels", "1")
        self.assertEqual(result["cleaned"], {"deleted": 2, "bytes": 2, "remaining": 1})
        self.assertEqual([p.exists() for p in (old, leftover, fresh, foreign)], [False, False, True, True])
        self.assertEqual(self.run_cli("cleanup", "--all")["deleted"], 2)
        self.assertEqual(list(self.cache.iterdir()), [foreign])

    def test_chosen_folder_is_never_cleaned(self):
        folder = self.home / "păstrate aici"
        old = self.seed(folder, "nvr-ch01-20200101T000000Z.jpg", 9000)
        result = self.run_cli("snapshot", "--channels", "1", "--output-dir", str(folder))
        self.assertNotIn("cleaned", result)
        self.run_cli("cleanup", "--all")
        self.assertTrue(old.exists())
        self.assertEqual(len(list(folder.iterdir())), 2)
        self.assertFalse(self.cache.exists())

    def test_count_limit_spares_recent_files(self):
        for n in range(503):
            self.seed(self.cache, f"nvr-ch01-20200101T{n:06d}Z.jpg", 2 + n / 1000)
        self.assertEqual(self.run_cli("cleanup")["deleted"], 3)

    @unittest.skipIf(os.name == "nt", "links need extra rights on Windows")
    def test_linked_cache_is_refused(self):
        other = self.home / "other"
        kept = self.seed(other, "nvr-ch01-20200101T000000Z.jpg", 99)
        self.cache.parent.mkdir()
        self.cache.symlink_to(other)
        self.assertEqual(self.run_cli("cleanup", "--all", code=2)["error"], "unsafe-folder")
        self.assertTrue(kept.exists())


if __name__ == "__main__":
    unittest.main()
