# Troubleshooting

Start with `health`, then split the problem in half. Is it one channel or all of them? Is live view affected, recording, or only remote access? What changed just before? Read the log around that time before restarting anything, because a restart can hide the cause.

## Cannot reach the recorder

Run `probe`.

| Result | Next check |
| --- | --- |
| Everything `no-answer` | Power, cable, address, VLAN or VPN. The address may have changed through DHCP |
| Web closed, 8000 or 554 open | The web port was changed or the web service is off. Ask for the configured port |
| Web open, `isapi.answers` false | Not a Hikvision device, a proxy in between, or ISAPI turned off |
| `asks_for` without digest | Check the web authentication setting. Basic sends the password readable over HTTP |
| Works locally, not remotely | Router, VPN or Hik-Connect. Do not open ports as a test |

## Login refused

Stop after one refusal. The number of attempts and the lock time depend on the model. One manual gives [7 attempts and 60 seconds](https://www.use-ip.co.uk/datasheets/hikvisionnvrusermanual.pdf), and a guide for newer recorders gives [5 attempts and 30 minutes](https://learncctv.com/?p=19765).

Have the user type the same login once in the web interface. If it works there, correct the vault entry. If the lock returns, find the program that keeps retrying with an old password, such as Home Assistant, a phone or another recorder. A user can also be limited to certain addresses. ONVIF has its own user list.

## One camera offline

`channels` shows `result`, the recorder's own reason. Typical ones are an unreachable network, a wrong password and a locked camera.

1. Compare with another camera on the same switch or PoE port. Check PoE power and the link light.
2. A camera that fails only at night may lack power for its infrared light.
3. Password refused: the camera's password was changed directly on it. Update it in the recorder's camera menu, typed by the user. Repeated retries by the recorder can lock the camera, so wait before judging.
4. Check that the address is unique. Cameras fresh from the factory often share one.
5. Move the cable to a port that works. If the fault follows the camera, suspect the camera or its cable.

Cameras on the recorder's own PoE ports are on a separate network behind it and are usually not reachable from the office network.

## Picture present, recording missing

Run `recordings` for the affected channel and for one that works, over the same time.

| Pattern | Likely cause |
| --- | --- |
| All channels stop at the same moment | Disk, power or restart |
| One channel stops, picture is fine | Its schedule, motion settings or disk group |
| Short segments only | Motion or event recording. Look at `types` |
| Footage appears hours away | Clock or `time_base` |
| Only old footage is missing | Overwritten. Compare with the [storage estimate](operations.md#storage-estimate) |

`get /ISAPI/ContentMgmt/record/tracks` shows the schedule. A full disk with `free_mb` 0 is normal while overwriting is on.

## Disks

| Status | Meaning |
| --- | --- |
| `ok`, `idle`, `sleeping` | Working, or resting |
| `unformatted` | New or unreadable. Formatting erases it, so first ask what was on it |
| `error`, `smartFailed`, `offline`, `notexist` | Export important footage from the healthy disks, then replace it |

The names differ between firmware versions. The helper reports anything it does not know as a problem and shows the original word. Check the disk's serial number on screen before pulling one out.

## Picture problems

| Symptom | Likely cause |
| --- | --- |
| Browser shows nothing, phone works | Browser plug-in or H.265. Compare with the sub stream |
| VLC or Frigate shows gray or broken images | Packet loss. Use RTSP over TCP and check the link |
| Smooth alone, stutters with many viewers | Session or bandwidth limit. Use the sub stream for grids |
| Remote client asks for a key or shows an encrypted stream | Stream encryption is on. The user enters the verification code themselves |
| Snapshot works, `streams` fails | RTSP port, rights, or the authentication type for RTSP |
| Codec shown as H.265 but other software cannot read it | H.265+ or H.264+ on the camera. Turn the plus variant off |

## Time is wrong

`clock_error_seconds` above zero means the recorder is ahead. Large corrections leave gaps or overlaps in the timeline, so note the old error for past footage. Then set the time server.

1. `get /ISAPI/System/time` and `get /ISAPI/System/time/ntpServers`.
2. Plan `set /ISAPI/System/time/ntpServers/1 --field hostName=…`. If the entry uses an address instead of a name, change `ipAddress`.
3. Plan `set /ISAPI/System/time --field timeMode=NTP`, spelled as in `/ISAPI/System/time/capabilities`.
4. Check again after an hour. Cameras can keep their own time and draw it on the picture.

A recorder without internet access needs a time server inside its own network.

## Events missing

`events` shows only what the recorder sends to clients. The event needs detection turned on, an arming schedule and the linkage “Notify Surveillance Center”. The user needs the right to be notified remotely. `heartbeats` above zero proves that the connection works, although not every model sends them.
