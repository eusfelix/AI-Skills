# Keyboard, mouse and firmware

Use only controls visible for this appliance and supported by the attached browser. Treat the local keyboard, browser shortcut handler, PiKVM HID emulation and target layout as distinct layers.

## Deliver one predictable input

1. Confirm the current port, target screen, selected field and whether a dialogue has appeared. An arbitrary click inside the stream can operate the target. Avoid clicking merely to focus when the pointer is over a control.
2. Check keyboard and mouse indicators separately. Idle indicators can change color during activity. If both devices fail while video works, inspect the USB data path, selected Switch port and emulation state. If only one shortcut fails, investigate local capture and layout first.
3. For an authorized test, use a harmless navigation key with an obvious focus change, or a few non-sensitive characters in an empty scratch field. Never test in a terminal command line, login, recovery prompt or destructive dialogue. Undo the test in the same field only when its effect is known.
4. Prefer a named PiKVM **Shortcuts** action when available. A browser or desktop may intercept a local key chord. Check **System → Shortcuts magic** for the configured key. When supported, press and release that key, then each modifier separately, then the intended non-modifier. Confirm the overlay and one target result. Avoid simulated key holds when release is unreliable.
5. For example, on an authorized Windows sign-in screen the target shortcut may be Ctrl+Alt+Del. On a different target the same sequence could restart the host. Do not send it to diagnose focus. On macOS distinguish Command and Option from the operator's keys. On Linux check desktop interception and whether the target is in a graphical session, TTY or bootloader.

## Text, OCR and commands

The Text menu can type through an emulated keyboard. Browser paste, PiKVM text entry and target clipboard operations are different. Inspect selected keymap, Caps Lock, Num Lock and target layout. Check punctuation such as minus, slash, quotes and colon before sending technical text. Romanian diacritics may require target-side entry.

- Use short visible chunks. Strip accidental final line breaks and control characters before typing. Keep the final submission separate and compare the entire visible command and prompt with the approved intent. If text wraps or differs, stop. Never send an unreviewed multiline block.
- OCR is an estimate. Double-check ambiguous characters such as 0/O and 1/l, especially for device names and disk IDs. Prefer direct user entry for secrets. Do not put credentials into Text, macros, clipboard logs or screenshots.
- Never record or replay an unknown macro. An authorized timed sequence needs a bounded count, a known stop control and continuous observation. Stop it before changing ports. Prefer a single observed key over a repeated sequence.

## Pointer alignment

- **Absolute:** use the visible target pointer. Check stream bounds after scrolling, changing zoom, fitting, stretching, resizing or entering fullscreen. Exclude toolbar, borders and letterboxing. Prefer a current viewport capture in the same coordinate system as the tool. A native video pixel is not necessarily a browser input unit.
- **Relative:** an available relative mode can help firmware that ignores absolute input. A click on the stream may capture the pointer. Esc releases browser capture. Confirm release visually before relying on Esc inside firmware. If the browser tool lacks relative motion or pointer lock, use keyboard navigation or arrange manual control. Do not map absolute coordinates in this mode.
- For optional offline conversion of a bounding rectangle from a native frame into viewport coordinates, see [the worked example](lab.md). Never use a calculated point for power, reset, drive changes, credential fields or destructive confirmation.

## BIOS, UEFI and one-time menus

Establish the exact board or server and its documented setup or boot-menu key. Do not assume F2, Delete or F12. If an authorized boot is already in progress, watch for the prompt, send the intended key once and wait for the expected menu title. If the human operator alone can see a live prompt, immediately hand off that one key for them to press while it is visible. Do not send a duplicate. If the timing window closes, let the current boot proceed and report it. A missed window does not authorize another restart.

Use the visible firmware legend. Inspect the highlighted entry after each movement. An instruction to inspect a setting ends before saving a change. For a one-time boot prefer the temporary boot entry, preserve the normal boot order and stop before storage changes. Follow [media and power boundaries](power-media.md).

References: [PiKVM shortcuts](https://docs.pikvm.org/shortcuts/) · [Mouse modes](https://docs.pikvm.org/mouse/) · [Text and OCR](https://docs.pikvm.org/webui/) · [Firmware troubleshooting](https://docs.pikvm.org/faq/).
