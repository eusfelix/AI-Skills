# Troubleshooting

Run `health` for the affected channels and one that works. Then make one read-only comparison that splits the problem in half. Is it one channel or all of them? Is live view affected, recording, or only remote access? What changed just before? Read the recorder's log around that time before restarting anything, because a restart can hide the cause.

## Cannot reach the recorder

Run `probe`.

| Result | Next check |
| --- | --- |
| Everything `no-answer` | Power, cable, address, VLAN or VPN. The address may have changed through DHCP |
| Web closed, 3000 or 3001 open | The web port was changed or the web service stopped. Ask for the configured port |
| Web open, 554 closed | RTSP port changed or turned off |
| All open, clients fail | Login, account lock or allow list |
| Works locally, not remotely | Router, VPN or the vendor's cloud. Do not open ports as a test |

## Login refused

Stop after one refusal. Try the same user once in the web interface, typed by the user. If it works there, the vault entry is wrong or the user lacks rights for network access. If the account is locked, wait and find the program that keeps retrying, such as an old integration. ONVIF can have a separate user list, so a refusal only in `onvif` does not prove that the password is wrong.

## One camera missing

1. Compare with another channel on the same switch or PoE port.
2. Check PoE power and the link light. A camera that fails only at night may lack power for its infrared light.
3. Check that the camera's address is unique. Two cameras fresh from the factory can both use the same default.
4. Check the password stored for that channel, especially if the camera was changed directly.
5. Move the cable to a port that works. If the fault follows the camera, suspect the camera or its cable.

Cameras on the recorder's own PoE ports are on a separate network. They are usually not reachable from the office network, and those ports must [not be connected to it](https://www.xvraid.com/how-to/tiandy-nvr-full-installation-guide.html).

## Picture present, recording missing

Check in this order.

If the recorder supports it, `recordings` with an interval shows exactly where the gaps begin. Match that moment with the log.

1. **Schedule.** Is recording set for this channel, day and type? With motion-only recording, an empty timeline can be correct.
2. **Clock.** A recorder with the wrong date files recordings under that date.
3. **Disk state.** Present, initialized, read-write, not full with overwriting turned off.
4. **Disk group or quota.** The channel must belong to a group that has a working disk.
5. **Load.** Compare the total bitrate with the limit on the model's sheet.

If a disk reports SMART errors, export the important footage first, then replace it. Avoid a full surface test on a failing disk before the export. Initialize only the new disk and check its serial number on screen.

## Picture problems

| Symptom | Likely cause |
| --- | --- |
| Browser shows nothing, phone works | Old web plug-in or H.265. Compare with the sub stream or another browser |
| VLC or Frigate shows gray or broken images | Packet loss. Use RTSP over TCP and check the link |
| Smooth alone, stutters with many viewers | Session or bandwidth limit. Use the sub stream for grids |
| Snapshot works, `streams` fails | RTSP port, rights or a different path. Ask `onvif` for the address |
| Same picture every time | Compare the drawn clock and `sha256`, then the live view |
| Black at night | Infrared, day and night mode, or a dirty dome |

## Time is wrong

`clock_offset_seconds` above zero means the recorder is ahead. The best fix is NTP with a server it can reach, set in the menus after the time zone. Check again after an hour. `set-time` is the quick correction and will drift again. Cameras may keep their own time and draw it on the picture. Large corrections leave gaps or overlaps in the timeline, so tell the user and note the old offset for past footage.
