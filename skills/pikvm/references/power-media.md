# Switch, ATX and virtual drives

First capture a minimal, non-sensitive state record. Keep it in the current task.

```text
Requested machine / permitted effect / stopping point
Appliance alias / hardware / KVMD version / browser tab
Selected video + USB port / intended ATX row / independent mapping
Current frame or signal / power evidence / other operators
Drive image alias / attached or disconnected / mode / active transfer or writes
Expected transition / wait limit / recovery path
```

Record unknowns explicitly. Differentiate missing telemetry from an off state. Resolve uncertainty affecting the requested action first. For a fleet use a separate record per host. Never reuse a previous tab's port mapping.

## Switch and host identity

On the official [PiKVM Switch](https://docs.pikvm.org/switch/), video and USB follow one selected port, while several ATX rows can remain active. Read the full **unit.port**, host label and row indicators for video, USB, power and disk activity. A beacon helps identify a physical connector. It cannot prove the identity of the attached OS.

Before switching, check for active input, another operator and virtual media in use. Switching can redirect HID or interrupt a mounted drive. Obtain authority for that impact. Select the intended port once. Wait for the active selection and fresh host evidence to agree. Recheck the intended row even when staying on the same screen. If labels, firmware identity and the inventory disagree, withhold input and power actions. Third-party switches may route video, USB and power independently.

## Power operations

Confirm the board is wired to the intended host and the desired button semantics match the actual UI. See the [ATX board](https://docs.pikvm.org/atx_board/) and [power action definitions](https://docs.pikvm.org/api/). Use the browser for the task. These definitions do not confer API access.

| Intent | Action boundary | Verification |
| --- | --- | --- |
| Check whether a machine is on | Read known-wired indicators and independent status. No button presses. | State the evidence and any disagreement. No signal alone is inconclusive. |
| Turn on a verified off host | Prefer an available explicit power-on control. A physical power button is state dependent. | Observe change in the correct power indicator and POST or other independently confirmed startup. |
| Graceful shutdown or reboot | Prefer an authorized OS action when possible. A short power press is interpreted according to host policy and might suspend or do nothing. | Wait through the expected shutdown interval. For reboot confirm a new boot transition and readiness. |
| Forced power-off or hard reset | Treat each as a separate disruptive action. Check exact permission, fallback, writes, backups, cluster quorum and dependent workloads. Never escalate automatically after a timeout. | Observe the intended off or restart transition on the same host and check for storage or service recovery issues. |

A reset can interrupt writes without ever showing a sustained off state. On a cluster node coordinate evacuation and HA checks with the platform procedure. Power cycling the PiKVM itself can remove the only recovery path.

**Ambiguous result.** If the page disconnects after one press, record the attempted action and time. Reacquire the same trusted session and verify port, power, boot stage and available independent monitoring. If evidence is insufficient, report an unknown outcome and stop. A second press can reverse the first.

## Mount, boot and detach

The [Mass Storage Drive guide](https://docs.pikvm.org/msd/) describes virtual CD/DVD and flash operation on supported hardware. The current guide targets KVMD 4.230 or newer. Check the installed version and controls. Do not upgrade or change USB configuration just to follow this page.

1. **Establish scope.** Distinguish upload, select, connect, one-time boot, install and cleanup. Confirm intended host and exact image, trusted source, architecture, expected size and publisher digest when available. Check free space and existing media. Never overwrite or detach someone else's active image.
2. **Choose the source.** Prefer a verified existing image. For local upload, confirm the browser's file picker can access the approved file. A file on the operator computer may be absent from an isolated browser. Hand off the picker when needed. For an explicitly requested remote binding verify the server, image identity, permission and network path from PiKVM. Remote availability must persist during use. Keep credentials and signed links out of logs.
3. **Observe completion.** Watch upload state and verify the completed stored image before connecting. A timed-out progress dialogue leaves the result unknown. Recheck the list and active operation before retrying. Keep PiKVM powered during uploads and writable media use.
4. **Select and connect.** Use read-only media by default. Choose CD/DVD or flash according to the image and target. Confirm the resulting connected state and device recognition on the target. Image selection, USB connection and firmware enumeration are separate milestones. A different media type may require a new USB attachment. A main USB reconnect can interrupt keyboard, mouse and storage together. Check the fallback control path and authority first.
5. **Boot only when requested.** Prefer a [one-time boot menu](input.md). Match the device and boot mode. If absent, check guest USB detection, emulation mode, target architecture, boot compatibility and trust policy. Do not weaken Secure Boot or alter persistent boot order to troubleshoot. Stop at the agreed recovery screen. Disk partitioning, formatting and OS installation require their own scope.
6. **Release carefully.** Before disconnecting, establish that the target no longer needs the media. A live rescue system may still read it. For writable media require completed writes and safe ejection. Disconnect only when appropriate, verify the state and confirm the intended boot path. Delete an uploaded image only when explicitly requested. If left attached, report why and which step remains.

If the task ends at “mount the ISO”, stop after confirming the connection and report whether target recognition was observed. Never reboot simply to prove that the image was mounted.
