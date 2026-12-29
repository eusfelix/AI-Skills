# Use the requested browser

Browser control is supplied by the agent host. No PiKVM API key, browser extension or Python package is required for the normal web workflow. Do not assume one browser's permissions carry into another.

## Select the surface

| User request | Procedure |
| --- | --- |
| “Use the built-in browser” or „Folosește browserul intern” | Prefer the client's native browser skill and tools. In OpenCode use its own browser instructions when available. The catalog's `in-app-browser` is a fallback for session handling. Inspect supported actions, list tabs and bind the chosen tab handle. |
| “Use my Chrome / Edge / Firefox / Safari window” | Find the named browser and the user-selected profile or window through an attached browser connector. Reuse its tab by identity. If it has no connector, use supported desktop interaction only within the requested surface and authorization. Check the foreground window before every system-level input. |
| “Use another browser” | Choose a supported, attached alternative within scope. Establish a separate authenticated session there. Keep the original quiet while testing. Compare the same appliance, port and mode without driving both sessions. |
| “I am already signed in” | Locate the original tab. If it is unavailable, identify the missing attachment or let the user complete that part. A new private profile cannot be assumed to share the session. |
| No explicit browser | Prefer a suitable existing attached session for the confirmed origin. Resolve ambiguous machines, profiles or accounts before interacting. |

A user's choice of an external browser can be fulfilled with live controls when supported, or step-by-step guidance when the browser is inaccessible. Ask before changing a specifically requested surface. Never copy cookies, session storage or an authenticated URL between clients. Do not open a debug port, force browser flags or switch to SSH, API, VNC or shell access to work around a missing browser capability.

## Trust and authentication

- Use the supplied or independently verified management address. Confirm scheme, host, port and any expected reverse-proxy path. Avoid guessing addresses or discovering devices. Stop on an unexpected redirect or certificate change. Verify the appliance and certificate through a trusted channel. Do not dismiss a certificate warning solely because the device is local.
- Use the host's manual takeover for credentials, MFA, client certificates or target unlock. Do not ask for passwords, recovery keys or one-time codes in notes. Suspend screenshots, OCR and input recording during private entry. If the tool cannot keep private entry private, return control to the user.
- After handoff, reselect the tab and check origin, PiKVM name, operator role, active port and host. A browser login says nothing about the identity or authorization of the target OS. Respect view-only access.
- If an essential local component is genuinely missing, offer to install it automatically from its official vendor in the correct client environment. Explain scope, permissions and restart effects. Obtain agreement if needed and verify the feature in that browser. A policy denial or missing profile attachment is a separate issue.

## First connection or return to an existing session

For an authorized new connection open the confirmed HTTPS address in the selected browser. After sign-in select **KVM** for the target display. On a direct link to an existing console, do not reload just to repeat login. Inspect **System** for the appliance identity, signal, HID and stream mode. Look for the stream's fit, maximize or fullscreen controls when the image is partially outside the window. If the toolbar is hidden, restore the normal view using the visible viewer controls. Recheck the new picture bounds before input.

For comparison, keep a short observation per browser with the same port, mode, signal and time window. A working external browser can narrow a fault in an integrated viewer. It does not grant consent to keep operating externally after a comparison.

## Match the tool to the evidence

1. Inspect a fresh accessible snapshot for the dashboard, KVM launch, toolbar, dialogs and active port. Use the actual labels and selected states. Close only overlays introduced by this workflow.
2. Inspect the rendered **video** with a current visual capture if permitted. Firmware and target applications are usually pixels inside the stream. A target button visible there is not necessarily a DOM button. If the snapshot lists only a video element, assess visual capability before diagnosing a blank host.
3. Check what the user sees when the screenshot is black. If the person sees live video in that same tab, the capture path is suspect. Do not steer a console you cannot see. Offer a manual step or an approved alternative surface.
4. Before sending input, check for another operator, active macro, dialog, wrong foreground application or host selection change. Pause competing input. If only point-and-click is available, prefer visible PiKVM controls over reserved local shortcuts.
5. On reload, login expiry or browser switch treat the old selection as stale. Read back the target and the pending action's result. A repeated click can toggle power, detach media or confirm a different dialog.

References: [Web UI overview](https://docs.pikvm.org/webui/) · [Authentication and 2FA](https://docs.pikvm.org/auth/) · [Reverse proxy](https://docs.pikvm.org/reverse_proxy/).
