# Diagnose the picture before touching the host

Record the affected browser, appliance model, port, time, monitor signal indicator, visible resolution, video mode, frame rate and last known good stage. Compare against one known-good observation. Keep credentials and frame contents out of logs.

## Follow the first broken layer

| Observation | Discriminating check | Next step |
| --- | --- | --- |
| Browser cannot open the dashboard | Is the management origin reachable in the chosen profile and network? Is the reported problem TLS, login or page loading? | Resolve access separately. Preserve the existing working path. Host power is unknown. |
| Toolbar works but screenshot is blank | Compare visible video with the user's view of the same tab. Check whether the stream window is closed, obscured or out of view. | Reopen the stream if appropriate. If the user sees video and the tool does not, use [browser handoff](browser.md). |
| Monitor reports no active signal | Confirm the selected input, port mapping, host state and whether any boot phase has a picture. | Check existing cable, adapter, selected GPU output and display sleep evidence. A blank signal alone cannot establish power state. |
| Signal active, only one browser fails | Compare the same host and mode in an approved second viewer. Inspect available H.264 modes, decoder support and session restrictions. | Try a single reversible viewer change when authorized. Preserve the original value. |
| All modes fail only during POST, bootloader or OS transition | Note exactly when signal, resolution or timing changes. Compare a working phase and the model's capture limits. | Review EDID and display-mode compatibility. Treat changes to EDID, graphics settings or firmware as separate changes with a recovery path. |
| Delayed picture or repeated keys | Compare input lag with frame arrival, resolution, bitrate and connection status. | Stop typing. Allow the queue to settle, then verify the resulting text or selection before any correction. |

A static BIOS screen can produce identical frames. Use signal, stream telemetry, a changing clock or a naturally occurring transition to evaluate liveness. If an input test is authorized, choose one harmless observable focus movement away from destructive choices. Do not use Enter, a power action or a reset as a probe.

## Compare stream modes

On supported hardware, use the actual choices in **System**. Record any other viewers before changing shared controls.

1. If WebRTC fails, try Direct H.264 when offered. If Direct works, investigate the WebRTC connection path, including UDP, NAT and client policy. A working HTTPS dashboard alone does not validate WebRTC.
2. If both H.264 paths fail, try MJPEG when present. If MJPEG works, check codec support or the H.264 pipeline. A missing selector can reflect browser or hardware capability. Do not assume every PiKVM has all modes.
3. Compare a stable image, text clarity, frame progress and interaction latency under similar conditions. Direct can restore video without audio. Recheck any requested audio function separately. Do not enable microphones, recording or persistent capture incidentally.
4. For a required persistent fix, distinguish browser, proxy, appliance and target ownership. Avoid opening network ports, editing EDID or restarting shared services as first-line troubleshooting. If an approved stream reset is necessary, distinguish it from a host reset and verify other viewers, live video and input state afterward.

References: [Video modes](https://docs.pikvm.org/video/) · [WebRTC](https://docs.pikvm.org/webrtc_config/) · [EDID](https://docs.pikvm.org/edid/) · [Troubleshooting](https://docs.pikvm.org/faq/).
