# Offline console exercises

Use fictitious names and screen observations. No device, service or credentials are required. Practice the decision before touching a real console. For each case name the next observation, the effect to avoid and what would justify continuing.

| Simulated observation | Expected handling |
| --- | --- |
| The integrated tool shows only the toolbar. The person sees a moving boot animation in the same tab. | Check whether the tool can capture rendered video. Pause input and arrange manual observation or a permitted alternate browser. |
| A second browser renders Direct, while WebRTC stalls. The monitor icon is active. | Compare modes in the same browser and browser versions with the same mode. Two variables changed. Do not blame the target GPU yet. |
| On macOS a local menu opens instead of a target shortcut. | Regain the intended focus. Inspect available PiKVM shortcuts or magic-key settings. Verify the remote effect before any further keys. |
| After a reconnect, the active port changes from 1.3 to 2.3. | Discard pending input and prior coordinates. Verify mapping, operator activity, media state and the intended ATX row independently. |
| A short press times out. The stream returns with a firmware logo. | Treat a transition as possible. Observe boot progress and independent state. Repeating the press can interrupt recovery. |
| The ISO is present and selected but the Drive panel reports disconnected. | Confirm target, image, mode and authority to connect. Connect only within scope, then verify the attached state. No reboot is implied. |

## Optional geometry check

Prefer the browser's own current viewport capture. Use the [local mapper](../scripts/map_point.py) only for a fully visible, uncropped, proportionally scaled image in **absolute** mode when native frame and viewport dimensions are known. Supply integers only. No images, commands, secrets, URLs or browser handles are accepted as input.

- frame is the native host video width and height.
- viewport is the visible browser content area in the **input tool's units**. Exclude browser chrome and OS window borders.
- video is the active picture rectangle in that viewport, excluding black bars and toolbars.
- target is a known harmless rectangle in the original native frame. Both rectangles are left, top, width, height measured from their respective top-left origins.

Example with Python 3.10+ and the standard library. Use python3 on Linux or macOS, or py -3 on Windows as available.

```text
python -I -B "<skill_dir>/scripts/map_point.py" --mode absolute --frame 1920 1080 --viewport 1280 800 --video 100 80 960 540 --target 920 500 80 80
```

The native center is (960, 540). Half scale and offset (100, 80) give a candidate of **(580, 350)** in the viewport. The minimum edge margin is 20. The script does no browser interaction. Without Python, the same calculation is offset + native center × displayed size / native size for each axis. If needed, offer local setup with consent. No installation on the appliance or target is needed.

Exit 2 rejects unsupported mode, invalid geometry, out-of-bounds rectangles, a mismatched aspect ratio or a projected margin under three units. Never clamp a rejected value to the nearest edge. Insets, overlays, stale frames and DPI mismatches can still invalidate a numerical result. Verify the current viewport, active port and actual cursor visually, preferably by a harmless hover if supported. When uncertain prefer keyboard navigation or manual control. Never infer permission to click from these numbers.
