# Interfaces and evidence

Tiandy publishes little about its web interface. Treat this page as a starting point and trust what the actual recorder answers. This skill was tested against a simulated recorder only.

| Level | Meaning |
| --- | --- |
| Documented | A manual or a reseller's product page for Tiandy says so |
| Same platform | Documented for a rebranded or closely matching device |
| Reported | Independent research or an integrator, not the vendor |

## Ports

| Port | Use | Level |
| --- | --- | --- |
| 80, 443 | Web interface | Documented, [NVR sheet](https://shopdelta.eu/nvr-tc-r3880-specibnv4-0-80-channels-pro-tiandy_l2_p23194.html) |
| 3000, 3001 | Desktop and phone clients. Some software asks for 3000 and then connects to [the next port](https://docs.patriotsystems.com/docs/6.13/tasks-and-modules/cctv/tiandy/) | Documented |
| 3002, 23002 | Also listed for the web interface | Documented |
| 554 | RTSP | Documented |
| 80 | ONVIF on cameras | Documented |
| 8082 | ONVIF on some cameras | [Reported](https://github.com/zb3/tiandy-research) |

Most can be changed. An open port shows that something listens, not that it is healthy.

## Live video

```text
rtsp://HOST:554/CHANNEL/STREAM
```

Stream 1 is main and 2 is sub, so channel 3 has `/3/1` and `/3/2`. The form `/1/1` is documented for the recorder and for [cameras](https://tiandy.by/info/faq/). Using the first number for other recorder channels is [reported](https://rtsp.me/en/how-to-stream-tiandy-camera-on-website.html), so confirm with `streams`.

Some guides list `/cam/realmonitor`, `/Streaming/Channels/101` or `/h264/ch01/main/av_stream` for Tiandy. These are the formats of other brands. Do not try them one by one with a login. Run `onvif`, which asks the device for its own addresses.

## Snapshot

```text
GET /CGI/Image/Channels/CHANNEL/Shoot
```

This returns a JPEG. It is documented for [OMNY PRO](https://nag.wiki/pages/viewpage.action?pageId=25104509) cameras, which share the factory address and the RTSP form of Tiandy (same platform). The documentation shows channel 1 on a camera. Other recorder channels depend on model and firmware. The helper answers with Digest when offered, otherwise with Basic. Over plain HTTP, Basic exposes the password to the local network.

## ONVIF

The helper uses the standard calls for time, device information, profiles and stream address. It signs with the recorder's own time, so a wrong clock does not cause a false rejection. It sends the login only to the configured host, even if the device announces another address. It omits the serial number.

Whether a given recorder exposes ONVIF to other programs, and on which port, is not confirmed. Some firmware needs it enabled or needs a separate ONVIF user. `no-onvif` does not mean the recorder is broken.

## Not covered

No reliable public description was found for searching or downloading recordings by address, for alarm events or for PTZ through `/CGI/`. Do not invent such addresses. Use the menus, the vendor's client or its SDK, which must be requested from Tiandy or the distributor.
