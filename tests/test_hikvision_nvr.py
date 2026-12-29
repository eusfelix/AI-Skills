"""Hikvision helper against a simulated recorder on loopback. No real device is contacted."""

from datetime import datetime, timedelta, timezone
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
from urllib.parse import unquote


SCRIPT = Path(__file__).resolve().parents[1] / "skills/hikvision-nvr/scripts/hikvision.py"
USER, PASSWORD = "viewer", 'synthetic "päss:/@'
JPEG = (b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x0b\x08\x04\x38\x07\x80\x01\x01\x11\x00"
        b"\xff\xda\x00\x02" + b"pixels" * 300 + b"\xff\xd9")
VIDEO = b"IMKH" + bytes(range(256)) * 40
NS = 'version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema"'
STAMP = "%Y-%m-%dT%H:%M:%S"
NTP = (f'<?xml version="1.0" encoding="UTF-8"?>\r\n<NTPServer {NS}>\r\n<id>1</id><!-- kept -->\r\n'
       "<hostName>old.example</hostName>\r\n<note/>\r\n<portNo>123</portNo></NTPServer>")


def digest_ok(header, method):
    p = {k: a or b for k, a, b in re.findall(r'(\w+)=(?:"((?:[^"\\]|\\.)*)"|([^\s,]+))', header)}

    def h(value):
        return hashlib.md5(value.encode()).hexdigest()
    ha1, ha2 = h(f"{USER}:{p['realm']}:{PASSWORD}"), h(f"{method}:{p['uri']}")
    middle = f"{p['nonce']}:{p['nc']}:{p['cnonce']}:{p['qop']}" if "qop" in p else p["nonce"]
    return p["username"] == USER and p["response"] == h(f"{ha1}:{middle}:{ha2}")


def status(code, name, sub):
    return (f"<ResponseStatus {NS}><requestURL>/x</requestURL><statusCode>{code}</statusCode>"
            f"<statusString>{name}</statusString><subStatusCode>{sub}</subStatusCode></ResponseStatus>").encode()


class Nvr(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, code, body=b"", kind="application/xml", extra=(), length=None):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body) if length is None else length))
        for name, value in extra:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        header = self.headers.get("Authorization")
        if header:
            self.server.logins += 1
            if digest_ok(header, self.command) and not self.server.refuse:
                return True
        self.reply(401, "<userCheck><lockStatus>unlock</lockStatus><retryLoginTime>4</retryLoginTime></userCheck>",
                   extra=[("WWW-Authenticate", 'Digest qop="auth", realm="DS-1", nonce="n0"')])
        return False

    def local_now(self):
        return datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=2)

    def handle_any(self):
        srv, path = self.server, self.path
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if not self.allowed():
            return
        srv.calls.append((self.command, path, body))
        if self.command == "PUT":
            if srv.drop_put:
                self.close_connection = True
                return
            if path.endswith("/ntpServers/1") and not srv.ignore_put:
                srv.ntp = body.decode()
            return self.reply(200, status(1, "OK", "ok"))
        if path == "/ISAPI/ContentMgmt/search":
            return self.search(body.decode())
        if path == "/ISAPI/ContentMgmt/download":
            if self.command != srv.download:
                return self.reply(405, status(4, "Invalid Operation", "methodNotAllowed"))
            if b"&amp;name=" not in body:
                return self.reply(400, status(6, "Invalid XML Content", "badXmlContent"))
            if b"broken" in body:
                self.close_connection = True
                return self.reply(200, VIDEO, "video/mp4", length=len(VIDEO) + 9)
            return self.reply(200, VIDEO, "video/mp4")
        if path.endswith("/picture"):
            track = int(path.split("/")[-2])
            if track == 201:
                return self.reply(403, status(4, "Invalid Operation", "lowPrivilege"))
            if track == 301 and "Proxy" not in path:
                return self.reply(404, status(4, "Invalid Operation", "notSupport"))
            if track == 401:
                return self.reply(200, b"<html>offline</html>")
            if track == 501:
                srv.busy += 1
                if srv.busy == 1:
                    return self.reply(503, status(2, "Device Busy", "deviceBusy"))
            return self.reply(200, JPEG, "image/jpeg")
        if path.endswith("/alertStream"):
            self.send_response(200)
            self.send_header("Content-Type", "multipart/mixed; boundary=b")
            self.end_headers()

            def alert(kind, state):
                return (f"--b\r\nContent-Type: application/xml\r\n\r\n<EventNotificationAlert {NS}><dynChannelID>3"
                        f"</dynChannelID><dateTime>2026-01-01T00:00:00+02:00</dateTime><eventType>{kind}</eventType>"
                        f"<eventState>{state}</eventState></EventNotificationAlert>\r\n").encode()
            for part in (alert("videoloss", "inactive"), alert("VMD", "active")[:90], alert("VMD", "active")[90:],
                         alert("VMD", "active"), alert("diskfull", "active")):
                self.wfile.write(part)
                self.wfile.flush()
            time.sleep(3)
            self.close_connection = True
            return
        answers = {
            "/ISAPI/System/deviceInfo": f"<DeviceInfo {NS}><deviceName>Hala</deviceName><model>DS-TEST</model>"
                "<serialNumber>PRIVATE-SN</serialNumber><macAddress>00:11</macAddress><firmwareVersion>V4.1"
                "</firmwareVersion></DeviceInfo>",
            "/ISAPI/System/status": f"<DeviceStatus {NS}><deviceUpTime>3600</deviceUpTime><CPUList><CPU>"
                "<cpuUtilization>7</cpuUtilization></CPU></CPUList></DeviceStatus>",
            "/ISAPI/System/time": f"<Time {NS}><timeMode>manual</timeMode><localTime>"
                f"{self.local_now() + timedelta(seconds=srv.drift):{STAMP}}+02:00</localTime></Time>",
            "/ISAPI/System/time/ntpServers/1": srv.ntp,
            "/ISAPI/System/Network/UPnP": f"<UPnP {NS}><enabled>true</enabled></UPnP>",
            "/ISAPI/System/Network/mail": f"<Mail {NS}><host>a</host><password></password></Mail>",
            "/ISAPI/System/evil": '<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>',
            "/ISAPI/ContentMgmt/Storage": f"<storage {NS}><hddList><hdd><id>1</id><status>ok</status><capacity>100"
                "</capacity><freeSpace>0</freeSpace><property>RW</property></hdd><hdd><id>2</id><status>smartFailed"
                "</status></hdd></hddList></storage>",
            "/ISAPI/ContentMgmt/InputProxy/channels": f"<InputProxyChannelList {NS}>" + "".join(
                f"<InputProxyChannel><id>{n}</id><name>Cam {n}</name><sourceInputPortDescriptor><ipAddress>192.0.2.{n}"
                "</ipAddress></sourceInputPortDescriptor></InputProxyChannel>" for n in (1, 2, 3))
                + "</InputProxyChannelList>",
            "/ISAPI/ContentMgmt/InputProxy/channels/status": f"<InputProxyChannelStatusList {NS}>" + "".join(
                f"<InputProxyChannelStatus><id>{n}</id><online>{o}</online><chanDetectResult>{r}</chanDetectResult>"
                "</InputProxyChannelStatus>" for n, o, r in
                ((1, "true", "connect"), (2, "false", "netUnreachable"), (3, "true", "connect")))
                + "</InputProxyChannelStatusList>",
            "/ISAPI/ContentMgmt/PTZCtrlProxy/channels/1/presets": f"<PTZPresetList {NS}><PTZPreset><enabled>true"
                "</enabled><id>4</id><presetName>Poarta</presetName></PTZPreset></PTZPresetList>",
        }
        if path not in answers:
            return self.reply(404, status(4, "Invalid Operation", "notSupport"))
        self.reply(200, answers[path])

    def search(self, body):
        """A recorder that stores one segment per hour until now, in local time or in UTC."""
        srv = self.server
        if srv.old_search and "<trackIDList>" in body:
            return self.reply(400, status(6, "Invalid XML Content", "badXmlContent"))
        start, end = (datetime.strptime(re.search(rf"<{t}>(.*?)Z<", body).group(1), STAMP)
                      for t in ("startTime", "endTime"))
        limit, position = (int(re.search(rf"<{t}>(\d+)<", body).group(1))
                           for t in ("maxResults", "searchResultPostion"))
        track = re.search(r"<trackID>(\d+)<", body).group(1)
        now = self.local_now() - timedelta(hours=0 if srv.base == "local" else 2)
        found = []
        if track == "101":
            hour = max(start, now - timedelta(days=4)).replace(minute=0, second=0)
            while hour < min(end, now):
                # The hour from 03:00 is missing, except today.
                if hour.hour != 3 or hour.date() == now.date():
                    found.append((hour, min(hour + timedelta(hours=1), now)))
                hour += timedelta(hours=1)
        page = found[position:position + limit]
        state = "NO MATCHES" if not found else "MORE" if position + limit < len(found) else "OK"
        self.reply(200, f"<CMSearchResult {NS}><responseStatus>true</responseStatus><responseStatusStrg>{state}"
                   f"</responseStatusStrg><numOfMatches>{len(page)}</numOfMatches><matchList>" + "".join(
                       f"<searchMatchItem><trackID>101</trackID><timeSpan><startTime>{a:{STAMP}}Z</startTime><endTime>"
                       f"{b:{STAMP}}Z</endTime></timeSpan><mediaSegmentDescriptor><codecType>H.265-BP</codecType>"
                       f"<playbackURI>rtsp://192.0.2.9/Streaming/tracks/101/?starttime={a:%Y%m%dT%H%M%SZ}&amp;name="
                       f"{srv.clip}&amp;size={len(VIDEO)}</playbackURI></mediaSegmentDescriptor><metadataMatches>"
                       "<metadataDescriptor>recordType.meta.hikvision.com/timing</metadataDescriptor></metadataMatches>"
                       "</searchMatchItem>" for a, b in page) + "</matchList></CMSearchResult>")

    do_GET = do_POST = do_PUT = handle_any


class RtspHandler(socketserver.StreamRequestHandler):
    def handle(self):
        while True:
            lines = []
            while (line := self.rfile.readline().decode().strip()):
                lines.append(line)
            if not lines:
                return
            method, url, _ = lines[0].split(" ")
            header = next((x.partition(": ")[2] for x in lines if x.startswith("Authorization")), "")
            code, body, extra = 200, b"", ""
            if method == "DESCRIBE":
                if not header or not digest_ok(header, method):
                    code, extra = 401, 'WWW-Authenticate: Digest realm="r", nonce="n1"\r\n'
                elif url.endswith(("/Streaming/Channels/101", "/Streaming/Channels/102")):
                    body = b"v=0\r\nm=video 0 RTP/AVP 96\r\na=rtpmap:96 H265/90000\r\n"
                else:
                    code = 404
            self.wfile.write(f"RTSP/1.0 {code} X\r\n{extra}Content-Length: {len(body)}\r\n\r\n".encode() + body)


class HikvisionTests(unittest.TestCase):
    def setUp(self):
        self.web = ThreadingHTTPServer(("127.0.0.1", 0), Nvr)
        self.rtsp = socketserver.ThreadingTCPServer(("127.0.0.1", 0), RtspHandler)
        self.rtsp.daemon_threads = True
        for name, value in {"logins": 0, "calls": [], "refuse": False, "drop_put": False, "ignore_put": False,
                            "download": "POST", "busy": 0, "drift": 0, "ntp": NTP, "old_search": False,
                            "base": "local", "clip": "ch01"}.items():
            setattr(self.web, name, value)
        for server in (self.web, self.rtsp):
            threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.cache = self.home / ".ai-skills-cache/hikvision-nvr"

    def run_cli(self, *args, code=0, **env):
        environment = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
                       "NVR_HOST": "127.0.0.1", "NVR_PORT": str(self.web.server_address[1]),
                       "NVR_USER": USER, "NVR_PASSWORD": PASSWORD, "PYTHONIOENCODING": "utf-8", **env}
        proc = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *args], text=True,
                              encoding="utf-8", capture_output=True, timeout=30, env=environment)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        for secret in (PASSWORD, json.dumps(PASSWORD)[1:-1], "PRIVATE-SN"):
            self.assertNotIn(secret, proc.stdout + proc.stderr)
        return json.loads(proc.stdout) if proc.stdout else proc.stderr

    def puts(self):
        return [call for call in self.web.calls if call[0] == "PUT"]

    def yesterday(self, start, end):
        day = datetime.now(timezone.utc) + timedelta(hours=2) - timedelta(days=1)
        return ["--from", f"{day:%Y-%m-%d}T{start}", "--to", f"{day:%Y-%m-%d}T{end}"]

    def test_info_and_get_hide_identifiers(self):
        result = self.run_cli("info")
        self.assertEqual(result["device"]["model"], "DS-TEST")
        self.assertEqual(result["clock"]["utc_offset_minutes"], 120)
        self.assertAlmostEqual(result["clock"]["clock_error_seconds"], 0, delta=3)
        answer = self.run_cli("get", "/ISAPI/System/deviceInfo")["answer"]["DeviceInfo"]
        self.assertEqual((answer["model"], answer["serialNumber"]), ("DS-TEST", "[hidden]"))
        self.assertEqual(self.run_cli("get", "/ISAPI/System/evil", code=1)["error"], "bad-answer")
        for path in ("/ISAPI/System/configurationData", "/ISAPI/../x", "/etc", "/ISAPI/a?b=c"):
            self.run_cli("get", path, code=2)

    def test_health_orders_findings(self):
        self.web.drift = 600
        result = self.run_cli("health")
        self.assertFalse(result["healthy"])
        self.assertEqual([f["code"] for f in result["findings"]],
                         ["disk-problem", "camera-offline", "clock-wrong", "no-recent-recording", "upnp-on", "no-ntp"])
        self.assertEqual(result["recorded_recently"], {"1": True, "3": False})
        self.assertEqual(result["channels"][1]["result"], "netUnreachable")
        self.assertEqual(self.puts(), [])

    def test_snapshot_errors_fallback_and_busy(self):
        result = self.run_cli("snapshot", "--channels", "1-5", code=1)
        self.assertEqual([x.get("error") for x in result["channels"]],
                         [None, "no-permission", None, "not-a-jpeg", None])
        self.assertEqual(result["channels"][0]["width"], 1920)
        self.assertEqual(Path(result["channels"][2]["file"]).read_bytes(), JPEG)
        self.assertEqual(len(list(self.cache.iterdir())), 3)
        first = result["channels"][0]
        self.assertIn("markdown line", result["delivery"])
        target = re.fullmatch(r"!\[Camera 1\]\((\S+)\)", first["markdown"]).group(1)
        self.assertNotIn("\\", target)
        self.assertEqual(Path(unquote(target)), Path(first["file"]))

    def test_one_wrong_login_stops_everything(self):
        self.web.refuse = True
        for command in (["snapshot", "--channels", "1-4"], ["health"], ["channels"], ["info"], ["reboot"],
                        ["recordings", "--channels", "1,2", *self.yesterday("10:00", "11:00")],
                        ["export", "--channel", "1", *self.yesterday("10:00", "11:00")]):
            with self.subTest(command=command[0]):
                self.web.logins = 0
                result = self.run_cli(*command, code=3)
                self.assertEqual(self.web.logins, 1)
                self.assertIn("retryLoginTime 4", json.dumps(result))

    def test_streams(self):
        result = self.run_cli("streams", "--channels", "1,2", "--rtsp-port", str(self.rtsp.server_address[1]), code=1)
        self.assertEqual(result["channels"][0]["streams"]["sub"]["tracks"], [{"kind": "video", "codec": "H265"}])
        self.assertEqual(result["channels"][1]["error"], "no-stream")

    def test_recordings_show_gaps_in_local_time_for_both_time_bases(self):
        # The simulated gap is at 03:00 as stored, so at 05:00 local time when stored in UTC.
        for base, gap, span in (("local", "03:00:00", ("01:00", "08:00")), ("utc", "05:00:00", ("02:00", "08:00"))):
            with self.subTest(base=base):
                self.web.base = base
                result = self.run_cli("recordings", "--channels", "1", *self.yesterday(*span))
                self.assertEqual(result["time_base"], base, result["time_base_evidence"])
                gaps = result["channels"][0]["gaps"]
                self.assertEqual([g["from"][11:] for g in gaps], [gap])
                self.assertEqual(result["channels"][0]["types"], {"timing": len(result["channels"][0]["segments"])})

    def test_search_reads_every_page_and_old_dialect(self):
        self.web.old_search = True
        end = datetime.now(timezone.utc) + timedelta(hours=2)
        span = ["--from", f"{end - timedelta(days=3):{STAMP}}", "--to", f"{end:{STAMP}}"]
        result = self.run_cli("recordings", "--channels", "1", *span)
        self.assertGreater(result["channels"][0]["count"], 65)
        self.assertFalse(result["channels"][0]["more_exist"])
        self.assertTrue(self.run_cli("recordings", "--channels", "1", *span, "--max-results", "50")
                        ["channels"][0]["more_exist"])

    def test_export_with_both_methods(self):
        for method in ("POST", "GET"):
            with self.subTest(method=method):
                self.web.download = method
                folder = self.home / f"probe {method}"
                result = self.run_cli("export", "--channel", "1", *self.yesterday("10:10", "11:50"),
                                      "--output-dir", str(folder))
                self.assertEqual(len(result["files"]), 2)
                self.assertIn("full path", result["delivery"])
                for entry in result["files"]:
                    self.assertEqual(Path(entry["file"]).read_bytes(), VIDEO)
                    self.assertEqual(entry["sha256"], hashlib.sha256(VIDEO).hexdigest())
                    self.assertTrue(entry["file"].endswith(".mpg"))
                self.assertEqual(len(list(folder.iterdir())), 2)

    def test_export_limits_and_broken_download(self):
        span = self.yesterday("10:10", "10:50")
        self.assertFalse(self.run_cli("export", "--channel", "1", *span, "--dry-run")["downloaded"])
        self.assertEqual(self.run_cli("export", "--channel", "3", *span, code=1)["error"], "no-recording")
        self.assertFalse(self.cache.exists())
        self.web.clip = "broken"
        result = self.run_cli("export", "--channel", "1", *span, code=1)
        self.assertEqual(result["files"][0]["error"], "truncated")
        self.assertEqual(list(self.cache.iterdir()), [])

    def test_events_ignore_heartbeats(self):
        result = self.run_cli("events", "--seconds", "1")
        self.assertEqual(result["heartbeats"], 1)
        self.assertEqual([(e["type"], e["channel"], e["count"]) for e in result["events"]],
                         [("VMD", "3", 2), ("diskfull", "3", 1)])

    def test_set_needs_the_matching_plan_and_keeps_the_rest(self):
        path = "/ISAPI/System/time/ntpServers/1"
        command = ["set", path, "--field", "hostName=a&b.example"]
        plan = self.run_cli(*command)
        self.assertEqual((plan["applied"], plan["before"]), (False, {"hostName": "old.example"}))
        self.run_cli(*command, "--confirm", "000000000000", code=2)
        # Another value and another state both invalidate the code.
        self.run_cli("set", path, "--field", "hostName=c", "--confirm", plan["confirm"], code=2)
        self.web.ntp = NTP.replace("123", "124")
        self.assertEqual(self.run_cli(*command, "--confirm", plan["confirm"], code=2)["error"], "plan-changed")
        self.assertEqual(self.puts(), [])
        self.web.ntp = NTP
        done = self.run_cli(*command, "--confirm", plan["confirm"])
        self.assertEqual(done["actual"], {"hostName": "a&b.example"})
        self.assertEqual(self.web.ntp, NTP.replace("old.example", "a&amp;b.example"))
        self.assertEqual(self.run_cli(*command)["already"], {"hostName": "a&b.example"})
        empty = ["set", path, "--field", "note=x"]
        self.run_cli(*empty, "--confirm", self.run_cli(*empty)["confirm"])
        self.assertIn("<note>x</note>", self.web.ntp)

    def test_set_refuses_dangerous_or_unclear_changes(self):
        for path, field in (("/ISAPI/ContentMgmt/Storage/hdd/1", "status=x"), ("/ISAPI/Security/users/1", "userName=x"),
                            ("/ISAPI/ContentMgmt/InputProxy/channels/1", "name=x"),
                            ("/ISAPI/System/factoryReset", "a=b"), ("/ISAPI/System/Network/interfaces/1", "a=b"),
                            ("/ISAPI/System/Network/mail", "host=b"), ("/ISAPI/System/time/ntpServers/1", "nope=1"),
                            ("/ISAPI/System/time/ntpServers/1", "password=1")):
            with self.subTest(path=path, field=field):
                self.run_cli("set", path, "--field", field, code=2)
        self.assertEqual(self.puts(), [])

    def test_set_reports_ignored_and_uncertain_changes(self):
        command = ["set", "/ISAPI/System/time/ntpServers/1", "--field", "hostName=x"]
        self.web.ignore_put = True
        self.assertEqual(self.run_cli(*command, "--confirm", self.run_cli(*command)["confirm"], code=1)["error"],
                         "not-verified")
        self.web.calls, self.web.drop_put = [], True
        self.assertEqual(self.run_cli(*command, "--confirm", self.run_cli(*command)["confirm"], code=1)["error"],
                         "uncertain")
        self.assertEqual(len(self.puts()), 1)

    def test_reboot_and_preset_need_confirmation(self):
        plan = self.run_cli("reboot")
        self.assertEqual(self.run_cli("ptz-preset", "--channel", "1")["presets"], {"4": "Poarta"})
        move = ["ptz-preset", "--channel", "1", "--preset", "4"]
        code = self.run_cli(*move)["confirm"]
        self.run_cli(*move, "--confirm", plan["confirm"], code=2)
        self.run_cli("ptz-preset", "--channel", "1", "--preset", "5", code=2)
        self.assertEqual(self.puts(), [])
        self.run_cli(*move, "--confirm", code)
        self.run_cli("reboot", "--confirm", plan["confirm"])
        self.assertEqual([c[1] for c in self.puts()],
                         ["/ISAPI/ContentMgmt/PTZCtrlProxy/channels/1/presets/4/goto", "/ISAPI/System/reboot"])

    def test_probe_sends_no_login(self):
        result = self.run_cli("probe", "--rtsp-port", str(self.rtsp.server_address[1]), NVR_USER="", NVR_PASSWORD="")
        self.assertEqual((result["isapi"]["status"], result["isapi"]["asks_for"]), (401, ["digest"]))
        self.assertEqual((self.web.logins, result["rtsp"]["status"]), (0, 200))

    def test_invalid_input_is_refused_before_connecting(self):
        for env in ({"NVR_HOST": "http://192.0.2.1"}, {"NVR_HOST": ""}, {"NVR_PORT": "0"}, {"NVR_PASSWORD": ""},
                    {"NVR_USER": "a\nb"}, {"NVR_HOST": "8.8.8.8"}):
            with self.subTest(env=env):
                self.run_cli("snapshot", "--channels", "1", code=2, **env)
        self.run_cli("snapshot", "--channels", "0", code=2)
        self.run_cli("snapshot", "--channels", "1", "--label", "../x", code=2)
        self.run_cli("recordings", "--channels", "1", "--from", "yesterday", "--to", "now", code=2)
        self.assertEqual((self.web.calls, self.web.logins), ([], 0))

    def seed(self, folder, name, hours):
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name
        path.write_bytes(b"x")
        os.utime(path, (time.time() - hours * 3600,) * 2)
        return path

    def test_cleanup_deletes_only_its_own_expired_files(self):
        old = [self.seed(self.cache, name, 30) for name in (
            "nvr-ch01-20200101T000000Z.jpg", "nvr-ch01-20200101T000000.mpg", "nvr-ch12-20200101T000000-3.mp4")]
        leftover = self.seed(self.cache, ".hikvision-abc_1.tmp", 2)
        fresh = self.seed(self.cache, "nvr-ch01-20200102T000000Z.jpg", 3)
        foreign = self.seed(self.cache, "holiday.mp4", 900)
        kept = self.seed(self.home / "păstrate", "nvr-ch01-20200101T000000Z.jpg", 900)
        self.assertEqual(self.run_cli("cleanup", "--dry-run")["would_delete"], 4)
        self.assertTrue(leftover.exists())
        self.run_cli("snapshot", "--channels", "1", "--output-dir", str(kept.parent))
        self.assertTrue(old[0].exists() and kept.exists())
        result = self.run_cli("snapshot", "--channels", "1")
        self.assertEqual(result["cleaned"], {"deleted": 4, "bytes": 4, "remaining": 1})
        self.assertTrue(fresh.exists() and foreign.exists())
        self.assertEqual(self.run_cli("cleanup", "--all")["deleted"], 2)
        self.assertEqual(list(self.cache.iterdir()), [foreign])

    @unittest.skipIf(os.name == "nt", "links need extra rights on Windows")
    def test_linked_cache_is_refused(self):
        kept = self.seed(self.home / "other", "nvr-ch01-20200101T000000Z.jpg", 99)
        self.cache.parent.mkdir()
        self.cache.symlink_to(kept.parent)
        self.assertEqual(self.run_cli("cleanup", "--all", code=2)["error"], "unsafe-folder")
        self.assertTrue(kept.exists())


if __name__ == "__main__":
    unittest.main()
