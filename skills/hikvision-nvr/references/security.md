# Security

**Main rule: the recorder is not reachable from the internet.** Use a VPN such as WireGuard for remote access. Hik-Connect avoids open ports but adds a dependency on a third party. In July 2026 the SANS Internet Storm Center described [new scans for ISAPI](https://isc.sans.edu/diary/Scans%20for%20Hikvision%20Intelligent%20Security%20API/33164) that look for exactly this kind of device.

## Known problems

Search the exact model and firmware again before giving a verdict, with `cve-research`. This list was checked in December 2026 and is not complete.

| Problem | What is known |
| --- | --- |
| [CVE-2025-66177](https://cvedato.com/cve/CVE-2025-66177) | Memory error in device discovery on many NVR, DVR and camera models with a build date before 250807. Reachable from the same network without a login |
| [CVE-2021-36260](https://www.cisa.gov/news-events/alerts/2021/09/28/rce-vulnerability-hikvision-cameras-cve-2021-36260) | Takeover without a login through the web server. Cameras, and [some NVR models](https://www.sentinelone.com/vulnerability-database/cve-2021-36260/) according to a secondary source. Reported as exploited |
| [CVE-2017-7921](https://nvd.nist.gov/vuln/detail/cve-2017-7921) | Old cameras that accept requests without a proper login. A recorder does not protect cameras that are reachable by themselves |

Compare the build date in `info` with [Hikvision's advisories](https://www.hikvision.com/en/support/cybersecurity/security-advisory/). A newer version number alone does not prove a fix. Without a vendor statement report “unknown” and rely on isolation. Do not run exploits to find out.

## Harden in this order

1. Remove port forwards for 80, 443, 554, 8000 and 8443 on the router and turn off UPnP on both sides. `health` reports UPnP on the recorder.
2. Put recorder and cameras in their own VLAN. Allow in only the VPN and the machines that need video. Block access out, except NTP and Hik-Connect if it is used.
3. Update the firmware of the recorder **and** of each camera.
4. Give every camera a password of its own, different from the recorder's.
5. Create one user per integration, limited to its channels. Keep admin for administration.
6. Keep the lock for repeated wrong logins on. Use digest, not basic, for web and RTSP.
7. Turn off what nobody uses, such as SSH, Telnet, SNMP, ONVIF and Hik-Connect.
8. Prefer HTTPS for the web page. RTSP still travels unencrypted, so keep it inside the VLAN or VPN.
9. Keep an exported configuration somewhere safe and check for firmware twice a year.

An open port 22 or 23 in `probe` is worth attention. After any suspicion of access from outside, use `cybersecurity`, save the logs and treat all passwords stored in the recorder as known.

## Privacy

Pictures of people are personal data. Take only the channels and times that the task needs. Opening a picture sends it to the model provider, so tell the user once if the cameras show private rooms, employees or customers. Do not publish pictures, serial numbers or verification codes. For recording rules, retention or employee monitoring, point to the applicable law and the responsible person instead of giving a legal verdict.

Some buyers have purchasing restrictions for Hikvision, for example public bodies in some countries. Mention it only for a purchase or a tender, and check the current rules.
