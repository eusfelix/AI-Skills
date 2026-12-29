# Integrations

Run `streams` first. Copy the address that answered 200 and note its codec. Give each program its own user with only the rights it needs. Use the sub stream for detection and grids and the main stream for recording.

An address with a login inside ends up in configuration files and logs, so use the program's variables. Characters such as `@ : / # ? %` in the password must be URL-encoded there. A simple way out is a long password made of letters and digits for this user.

## Frigate

The variables come from the container's environment, with names that [start with FRIGATE_](https://docs.frigate.video/configuration).

```yaml
cameras:
  gate:
    ffmpeg:
      inputs:
        - path: rtsp://{FRIGATE_RTSP_USER}:{FRIGATE_RTSP_PASSWORD}@192.0.2.30:554/Streaming/Channels/302
          input_args: preset-rtsp-generic
          roles: [detect]
        - path: rtsp://{FRIGATE_RTSP_USER}:{FRIGATE_RTSP_PASSWORD}@192.0.2.30:554/Streaming/Channels/301
          input_args: preset-rtsp-generic
          roles: [record]
```

Check the preset names against the installed Frigate version. Turn off H.264+ and H.265+ on these cameras. If two programs need the same camera, read it once with go2rtc and share it. Keep the go2rtc interface on the local machine or behind a login.

## Home Assistant

The [Hikvision integration](https://home-assistant.io/integrations/hikvision) supports recorders, with one camera entity per channel plus motion and line crossing sensors. According to its page:

- The user needs “Remote: Notify Surveillance Center/Trigger Alarm Output”. Some devices accept only an administrator.
- Web authentication must be set to digest/basic. On a recorder this is set on each camera.
- Changing the address or login means removing and adding the integration again.

Before blaming Home Assistant, run `events` and trigger the camera. If nothing arrives there, follow [events missing](troubleshooting.md#events-missing). For automations use `home-assistant`.

## Monitoring

Schedule the same vault command with `health` and absolute paths. Exit 0 means that the check ran, so read `healthy` and `findings` for the state. Exit 1 means it could not be completed and 3 that the login was refused. On 3 stop the job, since repeated runs can lock the account. Every 15 minutes is enough. Use `--hours 0` to skip the recording search on a busy recorder. The output holds camera names and addresses, so keep it out of public channels.

## Scheduled pictures and copies

Use `--output-dir` for a series that must be kept and decide how long, because nothing deletes that folder. Without it the files expire at the next run. For a nightly copy of footage, export short ranges one channel at a time and set `--max-gb`.

## VLC and quick tests

Open the address **without** a login and let VLC ask for it. A command with the password inside stays in the shell history and is visible to other processes.

## Another recorder or VMS

Prefer ONVIF or RTSP directly from the cameras if they are reachable, because the recorder is otherwise a single point of failure. ONVIF is [off by default](https://enpinfo.hikvision.com/hkwsen/unzip/20230410194813_20373_doc/GUID-F1E123C0-B6A5-4D2E-9F4C-17FBCDAE502A.html) on current devices and needs its own user, added under Maintenance → System Service → ONVIF or a similar menu. Whether a recorder offers all its channels over ONVIF depends on the model.
