# Menus and operations

Names follow the [recorder manual](https://tiandy.com.by/wp-content/uploads/instrukcje_ang/Network%20Video%20Recorder%20User%20Manual-UI.pdf) for the local interface, shown on the attached monitor. The web page and newer firmware may arrange them differently. Follow the visible labels and say when they differ.

| Task | Where |
| --- | --- |
| Model, versions, online users | Main Menu → System Maintenance → Information |
| Channel, recording, disk and network state | the other pages under Information |
| Logs, with a jump to the matching playback | System Maintenance → Log Management |
| Add, search or edit cameras | Cameras → Channels → Basic Configuration |
| Restart or update cameras from the recorder | Cameras → Channels → IPC Central Management |
| Recording schedule, holidays | Storage Setting → Recording |
| What happens when the disk is full | Storage Setting → Parameter |
| Disk groups and quotas | Storage Setting → Diskgroup Allocation |
| Disk purpose and initialization | System Setting → Disk Management → Basic Configuration |
| SMART and bad sectors | System Maintenance → Disk Detection |
| Time zone and NTP | System Setting → General Setting → Time Setting |
| Address, ports, allow and block lists | System Setting → Network Setting |
| Save or load the configuration | System Maintenance → Configuration |
| Export footage | Main Menu → Backup |

## Find and export footage

If `onvif` reports `recordings: true`, use `recordings` and `download` as described in the skill. Otherwise use the menus:

1. Get the channel, date and time range. Check the recorder's clock first with `onvif`, or by comparing the time on screen. If it is 7 minutes ahead, the event is 7 minutes later on the recorder. Watch for daylight saving time.
2. Search a wider range than asked, by channel and event type. No motion mark does not prove that nothing happened.
3. Export through Backup to a USB drive or backup disk, or with the vendor's desktop client.
4. **Play the exported file on another device** before saying it is saved. Keep the original and convert a copy. If the player shows no image, the video is probably H.265.
5. To turn a downloaded `.ts` into MP4 without quality loss, run `ffmpeg -i input.ts -c copy output.mp4`. Keep the original, because its `sha256` is the one reported.
6. For evidence, note the recorder, channel, recorder time, real time and SHA-256 of the file. Give it only to those entitled to it.

## Changes and their effects

Export the configuration before a change. Handle that file as a secret, because it can contain logins.

| Change | Effect to expect |
| --- | --- |
| Initialize a disk | Erases its recordings |
| Change the disk mode, group or RAID | Can make recordings unreachable or erase them |
| Reset To Default | Can remove cameras, network settings and users. Restarts |
| Import a configuration | Replaces settings. Restarts |
| Firmware update | Restarts and interrupts recording. A wrong file can disable the device |
| Change the address or a port | Breaks clients and integrations until updated |
| Allow list without your own address | [Locks you out](https://www.tiandy.sk/subory/navody/tiandy-smart-ip-camera-manual.pdf) |

For firmware, match the exact model and hardware version printed on the label and take the file from Tiandy or the distributor. Read the notes for the installed version. Agree on a time when missing recordings are acceptable and keep the power stable. Afterwards check every channel, the clock and a new recording.

## Lost password

Use the official recovery only.

1. The recovery mailbox or security question [set at activation](https://www.xvraid.com/how-to/tiandy-nvr-full-installation-guide.html), from the login screen.
2. Tiandy's SearchConfig Tool on the same network. It exports a file that the distributor or Tiandy support [answers with a code](https://www.cctvmanuals.com/2026/06/15/tiandy-nvr-ip-camera-password-reset/). The code is temporary.

Ask who owns the device and expect the distributor to ask for proof of purchase. Do not use a published exploit, even on the user's own recorder. It can damage the device and is not needed. Afterwards update the vault entry and every integration that used the old password, because their retries can lock the account.

## Storage estimate

One camera at 4 Mbit/s uses about 43 GB per day. Calculate GB per day as Mbit/s × 10.8 × the share of the day that is recorded, then add the cameras. Divide the usable disk space by the total to get days. Real bitrates vary, so compare with the oldest recording available.
