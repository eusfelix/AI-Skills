# Security

**Main rule: the recorder is not reachable from the internet.** Use a VPN such as WireGuard for remote access. The vendor's cloud avoids open ports but adds a dependency on a third party.

## Known problems

Search the exact model and firmware again before giving a verdict, with `cve-research`. This list was checked in December 2026 and is not complete.

| Problem | What is known |
| --- | --- |
| [Research from 2020](https://github.com/zb3/tiandy-research) | Remote recovery of the administrator password and full control on recorders and cameras. Named builds are DVRS 9.12.7 and 11.7.4, NVSS 13.6.1 and 22.1.0. The author does not know the full range and no vendor fix is mentioned |
| [Public exploit](https://www.exploit-db.com/exploits/48799) | Discloses logins through port 3001 on the same builds |
| [CVE-2017-15236](https://cyber.vumetric.com/vulns/tiandy) | Camera firmware 5.56.17.120 lets outsiders read settings through port 3001 |
| [CVE-2026-4187](https://app.opencve.io/cve/CVE-2026-4187) and others | Easy7 platform 7.17.0, which is server software and not the recorder. No vendor answer is recorded |

A newer build number alone does not prove a fix. Without a vendor statement report “unknown” and rely on isolation. Do not run exploits to find out.

## Harden in this order

1. Remove port forwards and UPnP for 80, 443, 554, 3000, 3001, 3002 and 23002. Check both the router and the UPnP page of the recorder.
2. Put recorder and cameras in their own VLAN. Allow in only the VPN and the machines that need video. Block access out, except NTP and the cloud if it is used.
3. Replace factory passwords on the recorder and on each camera. Manuals list well-known ones.
4. Create a live-view user for each integration, limited to its channels. Keep admin for administration.
5. Prefer HTTPS for the web page. RTSP still travels unencrypted, so keep it inside the VLAN or VPN.
6. Turn off services that nobody uses, such as Telnet, FTP and SNMP.
7. Keep an exported configuration somewhere safe and check for firmware twice a year.

An open port 23 in `probe` is worth attention, because older firmware was reported to have a built-in Telnet login. After any suspicion of access from outside, use `cybersecurity`, save the logs and treat all passwords stored in the recorder as known.

## Privacy

Pictures of people are personal data. Take only the channels that the task needs. Opening a picture sends it to the model provider, so tell the user once if the cameras show private rooms, employees or customers. Show pictures in the conversation where they were asked for and do not send them to a messaging service, mail or link on your own. Do not publish pictures, serial numbers or P2P codes. For recording rules, retention or employee monitoring, point to the applicable law and the responsible person instead of giving a legal verdict.

Some buyers have purchasing restrictions. Tiandy was added to the [United States Entity List](https://www.wiley.law/alert-US-Commerce-Department-Adds-Dozens-of-High-Tech-Chinese-Companies-to-Entity-List) in December 2022. Mention it only for a purchase or a tender.
