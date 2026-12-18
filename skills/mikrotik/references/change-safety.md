# Recovery and change control

## Before the first write

Record current values and the management path (source subnet, ingress interface, firewall acceptance, route back). Confirm the target identity, exact RouterOS release, privileges and free storage. Choose a unique tag such as `mt-20261015-143000-a1b2`; check it does not collide with an existing file/scheduler.

Create an on-device binary backup and text export. Decide the backup encryption/password handling before saving; binary backups contain secrets and modern RouterOS does not guarantee encryption when no password is supplied. Never infer encryption from “v7”. Use version-supported export options that hide secrets (v6 `hide-sensitive`; v7 hides sensitive fields by default). The text export omits some state such as passwords, certificates and keys; it is not a complete substitute for a binary backup. Neither artifact is a portable full-device image.

Inspect `/file print detail` for the exact `.backup` and `.rsc` files, their nonzero sizes and creation time. Check for export errors. If saving fails or storage is insufficient, stop the dependent change and report the missing recovery artifact; do not delete unrelated files to make room.

## Actual Safe Mode

In a persistent RouterOS terminal, Ctrl+X enters Safe Mode; verify the `<SAFE>` prompt. Keep the owning session open through changes and validation. Ctrl+X releases/commits it; Ctrl+D exits and rolls changes back. `/quit` does not provide the same rollback behavior. An abnormal disconnect triggers rollback after the session timeout, not necessarily immediately. Avoid taking over another operator's Safe Mode.

Safe Mode tracks changes across sessions and has a finite history (documented as 100 actions); overflowing it can release protection. Keep batches small. It does not make reboot, reset, external side effects or every operational command reversible. Do not send Ctrl+X through a stateless one-command wrapper and call it protected.

## One-shot execution and rollback timers

For a management-risk change without a persistent Safe Mode session:

1. Derive narrow inverse commands from the observed prior state. Review their match counts and dependencies. Prefer restoring specific values to restoring an entire device and rebooting.
2. Confirm an alternate management/recovery route or an operator able to recover locally. If no reliable recovery can be prepared, do not perform the dependent risky change.
3. Check the scheduler/script facilities and required policies on this device. New device-mode restrictions may block them. Do not elevate unrelated privileges or disable protections to work around this.
4. Schedule a uniquely named rollback at a concrete future time using the router's clock/date syntax. Read back enabled state, `next-run`, command body and permissions. Validate the timing/execution mechanism with a harmless disposable event when it has not been established for this target; then remove that exact event.
5. Apply a small change, test traffic and reconnect through the intended management path. Disarm the exact rollback only after success; inspect that it is actually gone/disabled. If checks fail, use the approved inverse/recovery plan and verify restoration.

Do not reuse `start-time=startup interval=5m` as a guaranteed “five minutes from now” timer. Startup and recurring scheduler semantics are different from an absolute deadline, and reboots affect timing. Never rely on an unattended `/system backup load` without verifying its password/prompt behavior, permissions and reboot consequences on the target. A planned restore is explicitly part of the recovery authorization.

On a transport timeout, inspect current state before repeating a write. Use exact object names/IDs for rollback and cleanup; no broad `find name~"mt-"` removals. If recovery is still needed, preserve its artifacts and protection rather than following a blanket “always disarm at the end” instruction.

## Thirty-day retention

After verified success, schedule cleanup only if explicitly authorized for the exact task filenames, scheduler name and retention interval. Compute the absolute date using the router's verified clock/timezone and preserve required recovery backups. Use syntax supported by that exact release (older month-name dates and newer ISO dates differ); read back `next-run` to prove the intended date. Prefer an absolute one-shot schedule to a startup-relative recurring countdown.

A cleanup event should remove only `mt-TAG.backup`, `mt-TAG.rsc` and `mt-clean-TAG`. Verify those names against the task manifest before creating it. Never delete other users' files, other tasks' backups or every scheduler matching a prefix. If cleanup scheduling is unavailable, preserve the files and clearly report manual cleanup due date instead of claiming automatic cleanup exists.

Official sources to consult for the detected release:

- [Configuration Management / Safe Mode](https://manual.mikrotik.com/docs/getting-started/configuration-management/)
- [Backup](https://manual.mikrotik.com/docs/getting-started/configuration-management/backup/)
- [Scheduler semantics (archived official reference)](https://help.mikrotik.com/docs/spaces/ROS/pages/40992881/Scheduler)

These sources establish the workflow; validate exact command parameters against the target version's CLI help and current official documentation. Do not assume the latest manual exactly describes an older device.
