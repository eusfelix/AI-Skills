# Interfaces and evidence

This skill was tested against a simulated recorder only, not on a real Hikvision device. Models and firmware differ, so trust what the actual recorder answers.

| Level | Meaning |
| --- | --- |
| Documented | Hikvision's own ISAPI documentation says so |
| Reported | Projects or integrators that use it on real devices |
| Unconfirmed | Commonly used, but no source was checked for this skill |

Hikvision shares the current developer guides per model [after a licence agreement](https://tpp.hikvision.com/tpp/ISAPI_Search). The sources below are older public guides, so `not-supported` is a normal answer.

## Ports

| Port | Use |
| --- | --- |
| 80, 443 | Web interface and ISAPI |
| 554 | RTSP |
| 8000 | Vendor clients such as iVMS-4200, 8443 for the encrypted variant on newer firmware (unconfirmed) |

Most can be changed. An open port shows that something listens, not that it is healthy.

## Numbers

A stream is the channel × 100 plus 1 for main or 2 for sub, so channel 3 has 301 and 302. This is [documented](https://enpinfo.hikvision.com/unzip/20201110210551_77443_doc/GUID-515FF2B5-5E01-4F03-8B81-4CA5BD621965.html). On a DVR that mixes analog and network cameras, the network cameras [continue after the analog ones](https://www.smartrtsp.com/guides/hikvision-nvr-rtsp-channel-101-102), for example from 17. Use the numbers from `channels`, not the order of the ports.

## Addresses the helper uses

| Address | For | Level |
| --- | --- | --- |
| `/ISAPI/System/deviceInfo`, `/System/status`, `/System/time` | `info`, `health` | [Reported on DS-7608NI-K2](https://github.com/centreon/centreon-plugins/issues/3211) |
| `/ISAPI/ContentMgmt/Storage` | Disks | [Reported](https://github.com/CamioCam/rtsp/issues/123) |
| `/ISAPI/ContentMgmt/InputProxy/channels`, `…/status` | Network cameras | [Documented](https://ipvm-uploads.s3.amazonaws.com/uploads/10b4/c3cf/HIKVISION%20ISAPI_2.0-RaCM%20Service.pdf). The `online` field is [reported](https://techlogics.net/cctv/hikvision-alarm-host.php) |
| `/ISAPI/System/Video/inputs/channels` | Analog cameras | Reported, same project |
| `/ISAPI/Streaming/channels/301/picture` | Snapshot | Documented. The fallback under `StreamingProxy` is unconfirmed |
| `/ISAPI/ContentMgmt/search` | Recordings | Documented, same guide as the channels |
| `/ISAPI/ContentMgmt/download` | Export | [POST reported on a camera](https://github.com/cfryanr/hikvision-download-assistant/blob/master/README.md). The helper falls back to GET |
| `/ISAPI/Event/notification/alertStream` | `events` | Reported, alarm host project above |
| `/ISAPI/System/reboot`, `/ISAPI/System/Network/UPnP` | `reboot`, `health` | [Documented](https://vcentri.com/load/131/teach/1_01bcb27c9c5b05dc9d2d8e5ff801cf9b9b4e965a.pdf) |
| `/ISAPI/PTZCtrl/channels/3/presets/1/goto` | `ptz-preset` | Unconfirmed, also under `ContentMgmt/PTZCtrlProxy` |
| `rtsp://HOST:554/Streaming/Channels/301` | `streams` | Reported. The documented form adds `/ISAPI` in front |

Useful with `get`:

| Address | Shows |
| --- | --- |
| `/ISAPI/System/time/ntpServers` | [Time servers](https://pkg.go.dev/github.com/dumacp/go-hikvision/isapi). `set` changes one entry, such as `…/ntpServers/1` |
| `/ISAPI/ContentMgmt/record/tracks` | Recording schedule per stream, documented |
| `/ISAPI/Streaming/channels/301` | Codec, resolution, frame rate |
| `/ISAPI/System/workingstatus/hdStatus?format=json` | Disks on newer firmware, reported |
| `/ISAPI/System/time/capabilities` | Allowed values. Many addresses accept `/capabilities` |

The helper hides passwords, keys and serial numbers in `get` and refuses addresses that export the configuration or certificates.

## The meaning of Z

Search times end in Z, which should mean UTC. Some recorders [write their local time there](https://github.com/odanree/wildlife-detector/pull/222), while [other sources](https://www.smartrtsp.com/guides/hikvision-nvr-rtsp-channel-101-102) describe real UTC. The helper searches for the newest recording. If one reading would place it in the future, the other is proven. Without a recent recording it can only assume. If the clock in the picture disagrees, repeat with `--time-base local` or `--time-base utc`.

With `utc`, the helper uses today's offset from UTC. For footage from the other side of a daylight saving change, the result is off by one hour.
