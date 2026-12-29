# Integrations

Run `streams` first. Copy the address that answered 200 and note its codec. Give each program its own live-view user. Use the sub stream for detection and grids and the main stream for recording.

An address with a login inside ends up in configuration files and logs, so use the program's variables. Characters such as `@ : / # ? %` in the password must be URL-encoded there. A simple way out is a long password made of letters and digits for this user.

## Frigate

The variables come from the container's environment, with names that [start with FRIGATE_](https://docs.frigate.video/configuration).

```yaml
cameras:
  gate:
    ffmpeg:
      inputs:
        - path: rtsp://{FRIGATE_RTSP_USER}:{FRIGATE_RTSP_PASSWORD}@192.0.2.20:554/3/2
          input_args: preset-rtsp-generic
          roles: [detect]
        - path: rtsp://{FRIGATE_RTSP_USER}:{FRIGATE_RTSP_PASSWORD}@192.0.2.20:554/3/1
          input_args: preset-rtsp-generic
          roles: [record]
```

Check the preset names against the installed Frigate version. If two programs need the same camera, read it once with go2rtc and share it, which spares the recorder. Keep the go2rtc interface on the local machine or behind a login, because [access to it is dangerous](https://github.com/AlexxIT/go2rtc).

## Home Assistant

Use the ONVIF integration if `onvif` works, otherwise Generic Camera with the RTSP address and TCP transport. Enter the login in the separate fields. If only the browser shows nothing, suspect H.265. Set the sub stream to H.264, or pass it through go2rtc. For automations use `home-assistant`.

## VLC and quick tests

Open the address **without** a login and let VLC ask for it. A command with the password inside stays in the shell history and is visible to other processes.

## Another recorder or VMS

Prefer ONVIF, then RTSP with one entry per channel. Connect to the cameras directly if they are reachable, because the recorder is otherwise a single point of failure and limits the number of viewers. The other way round, a Tiandy recorder accepts foreign cameras under Cameras → Channels → Basic Configuration → Customized Adding, as ONVIF or RTSP.

## Monitoring

`health` gives one verdict for a scheduled job. For each channel it takes two pictures a few seconds apart and compares them, checks the main stream and compares the recorder's clock with this computer.

```text
python -I -B "VAULT" run --project "ROOT" nvr:NVR -- python -I -B "<skill_dir>/scripts/tiandy.py" health --channels 1-8
```

| Exit | Meaning | What the job should do |
| --- | --- | --- |
| 0 | All good | Send the heartbeat |
| 1 | `problems` lists the channel and the check | Alert after two runs in a row |
| 3 | Login refused | **Stop the job** and alert, since repeated runs can lock the account |
| 125 | The vault could not start it | Check the entry and the account that runs the job |

Every 5 to 15 minutes is enough. Send only the heartbeat or the short list of problems to an outside service, never pictures. `same-picture` can be a false alarm on a static or synthetic image, so confirm with the clock drawn on it, or use `--gap 0` to skip the comparison. Health does **not** prove that recording works. Once a day run `recordings` for the last 24 hours where the recorder supports it, and expect gaps with motion-only recording.

## Scheduled pictures

Schedule the vault command with absolute paths. Use `--output-dir` for a series that must be kept and decide how long, because nothing deletes that folder. For a check that only looks for a fault, leave it out and the pictures expire on their own.

Never put `--approved` in a scheduled job unless the user asked for exactly that action to repeat.
