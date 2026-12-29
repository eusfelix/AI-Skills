"""Tiandy helper against a simulated NVR on loopback. No real device is contacted."""

import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/tiandy-nvr/scripts/tiandy.py"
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
        body = self.rfile.read(int(self.headers["Content-Length"])).decode()
        ns = 'xmlns:s="http://www.w3.org/2003/05/soap-envelope" xmlns:t="urn:x"'

        def soap(inner):
            self.reply(200, f"<s:Envelope {ns}><s:Body>{inner}</s:Body></s:Envelope>".encode(), "text/xml")
        if "GetSystemDateAndTime" in body:
            now = time.gmtime(time.time() + 7200)
            return soap("<t:UTCDateTime><t:Time><t:Hour>%d</t:Hour><t:Minute>%d</t:Minute><t:Second>%d"
                        "</t:Second></t:Time><t:Date><t:Year>%d</t:Year><t:Month>%d</t:Month><t:Day>%d"
                        "</t:Day></t:Date></t:UTCDateTime>" % (now[3], now[4], now[5], now[0], now[1], now[2]))
        part = {k: re.search(rf"<\w+:{k}[^>]*>([^<]*)<", body).group(1)
                for k in ("Password", "Nonce", "Created")}
        good = base64.b64encode(hashlib.sha1(base64.b64decode(part["Nonce"]) + part["Created"].encode()
                                             + PASSWORD.encode()).digest()).decode()
        if part["Password"] != good or self.server.refuse:
            return soap("<s:Fault><s:Subcode>ter:NotAuthorized</s:Subcode></s:Fault>")
        self.server.stamps.append(part["Created"])
        if "GetDeviceInformation" in body:
            return soap("<t:Manufacturer>Tiandy</t:Manufacturer><t:Model>TC-TEST</t:Model>"
                        "<t:FirmwareVersion>V1</t:FirmwareVersion><t:SerialNumber>PRIVATE-SN</t:SerialNumber>")
        if "GetCapabilities" in body:
            # A hostile or misconfigured address must not receive the login.
            port = self.server.server_address[1]
            return soap(f"<t:Media><t:XAddr>http://192.0.2.99:{port}/onvif/media</t:XAddr></t:Media>")
        if "GetProfiles" in body:
            return soap('<t:Profiles token="p1"><t:Name>main</t:Name><t:VideoEncoderConfiguration>'
                        "<t:Encoding>H264</t:Encoding><t:Resolution><t:Width>1920</t:Width>"
                        "<t:Height>1080</t:Height></t:Resolution></t:VideoEncoderConfiguration></t:Profiles>")
        soap("<t:MediaUri><t:Uri>rtsp://a:b@192.0.2.10:554/1/1</t:Uri></t:MediaUri>")


class RtspHandler(socketserver.StreamRequestHandler):
    def handle(self):
        while True:
            lines = []
            while (line := self.rfile.readline().decode().strip()):
                lines.append(line)
            if not lines:
                return
            self.server.requests.append(lines)
            method, url, _ = lines[0].split(" ")
            header = next((x.partition(": ")[2] for x in lines if x.startswith("Authorization")), "")
            status, body, extra = 200, b"", ""
            if method == "DESCRIBE":
                if not header or not digest_ok(header, method) or self.server.refuse:
                    status, extra = 401, 'WWW-Authenticate: Digest realm="r", nonce="n1"\r\n'
                elif url.endswith(("/1/1", "/1/2", "/7/2")):
                    body = SDP
                else:
                    status = 404
            self.wfile.write(f"RTSP/1.0 {status} X\r\n{extra}Content-Length: {len(body)}\r\n\r\n".encode() + body)


class TiandyTests(unittest.TestCase):
    def setUp(self):
        self.web = ThreadingHTTPServer(("127.0.0.1", 0), Nvr)
        self.rtsp = socketserver.ThreadingTCPServer(("127.0.0.1", 0), RtspHandler)
        self.rtsp.daemon_threads = True
        self.web.mode, self.web.nonce, self.web.refuse, self.rtsp.refuse = "digest", "n0", False, False
        self.web.logins, self.web.paths, self.web.stamps, self.rtsp.requests = [], [], [], []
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
                for entry in result["channels"]:
                    self.assertEqual((entry["width"], entry["height"]), (1920, 1080))
                    self.assertEqual(Path(entry["file"]).read_bytes(), JPEG)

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
