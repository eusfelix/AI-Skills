# Menus and operations

Names vary between the older and the newer interface, and between the monitor and the web page. The paths below come from a [2021 manual](https://us-legacy.hikvision.com/en/system/files_force/manual/user_manual_of_deepinmind_nvr_v4.40.700_20210302.pdf?download=1) and a [2015 manual](https://www.use-ip.co.uk/datasheets/hikvisionnvrusermanual.pdf). Follow the visible labels and say when they differ.

| Task | Newer | Older |
| --- | --- | --- |
| Recording schedule | Storage → Schedule → Record | Menu → Record → Schedule |
| Disks, initialization | Storage → Storage Device | Menu → HDD → General |
| Logs | Maintenance → Log Information | Menu → Maintenance → Log Information |
| Export footage | File management or playback | Menu → Export |
| Hik-Connect and stream encryption | System → Network → Advanced → Platform Access | Network settings |

## Find and export footage

1. Get the channel, date and time range. Read `clock_error_seconds` from `info`. If the recorder is 7 minutes ahead, the event is 7 minutes later on the recorder.
2. Run `recordings` over a wider range than asked. No motion mark does not prove that nothing happened.
3. Run `export --dry-run` for the size, then `export` with `--output-dir`. It stops above 4 GB unless `--max-gb` is raised. Tell the user the size before a large download, which also loads the recorder.
4. Check that every file has no `error` or `note` and that `not_tried` is 0.
5. For evidence, note the recorder, channel, recorder time, clock error, export time and the `sha256` of each file. Keep the original and work on a copy. Give it only to those entitled to it.

If `export` is not supported, use the recorder's Export menu with a USB drive, or iVMS-4200.

### Play and trim

`container` shows what was received. `hikvision-ps` and `mpeg-ps` open in VLC or in Hikvision's VSPlayer. If a player shows no image, the video is probably H.265. With ffmpeg installed, repack a copy without loss:

```text
ffmpeg -i "in.mpg" -c copy "out.mp4"
ffmpeg -ss 00:12:00 -i "in.mpg" -t 90 -c copy "clip.mp4"
```

A cut without re-encoding starts at the nearest key frame. If the sound format does not fit in MP4, add `-an` and say that the sound was left out.

## Changes and their effects

Export the configuration before a change. Handle that file as a secret, because it can contain logins.

| Change | Effect to expect |
| --- | --- |
| Initialize a disk | Erases its recordings |
| Change the storage mode, group or RAID | Can make recordings unreachable or erase them |
| Restore defaults | Can remove cameras, network settings and users. Restarts |
| Import a configuration | Replaces settings. Restarts |
| Firmware update | Restarts and interrupts recording. A wrong file can disable the device |
| Change the address or a port | Breaks clients and integrations until updated |
| Reboot | A few minutes without recording |

For firmware, match the exact model, hardware version and region on the label, and take the file from Hikvision or the distributor. Read the notes for the installed version, because some updates need an intermediate one. Agree on a time and keep the power stable. Afterwards run `health` and check a new recording.

## Lost password

Use the official recovery only. The options depend on what was set at activation.

1. On the monitor or the web login page choose Forgot Password. It offers a GUID file, security questions, a reserved e-mail address or [Hik-Connect](https://pinfo.hikvision.com/hkwsen/unzip/20250331143901_46192_doc/GUID-295B601F-2695-4519-A03E-CD8DC9B6835E.html), where the app scans a code from the recorder's monitor.
2. Otherwise use Hikvision's SADP tool on the same network. It exports a file that [Hikvision support](https://www.hikvision.com/ca-en/support/password-reset) or the distributor answers.

Ask who owns the device. Do not use a published exploit or a third-party reset generator, even on the user's own recorder. Afterwards update the vault entry and every integration that used the old password, because their retries can lock the account.

## Storage estimate

One camera at 4 Mbit/s uses about 43 GB per day. Calculate GB per day as Mbit/s × 10.8 × the share of the day that is recorded, then add the cameras. Divide the usable disk space by the total to get days. Compare with reality by using the `bytes` from `recordings` for one full day.
