---
name: mikrotik
description: "Diagnose and configure MikroTik RouterOS, including WinBox, bridge VLANs, WAN failover, firewall, NAT, VPN and queues over SSH or API."
---

# MikroTik RouterOS

## Trace a real client flow

Write the failing source, ingress port, VLAN, destination, protocol and expected egress. Separate traffic to the router from forwarded traffic and router-originated tests. Map bridge membership and tagging, selected routing table, filter order, translations and return path. Check which path is hardware-offloaded or accelerated before treating a quiet counter as proof.

Example. A guest receives DHCP but cannot reach HTTPS. Check gateway and DNS, then one fresh TCP connection from that guest. Compare forwarding and translation counters over the same interval, including return traffic. A router ping exercises a different path. Keep existing sessions intact while testing.

The catalog's Automatic Mode preference and RouterOS interactive Safe Mode serve different purposes. Keep device recovery protection for access-sensitive work.

## Safe mode for sensitive decisions

Use `safe-mode` alongside this skill to respect the user's selected Safe Mode or Automatic Mode for the session. Follow applicable runtime permissions and verify technical outcomes.

Resolve the user's concrete networking problem with the smallest verified change. Prefer SSH and the LAN management path. Use the target, username and authentication supplied for this task or an explicitly selected saved connection. Never guess a target or default password. Local helpers require Node.js 22+, PowerShell and OpenSSH.

## Required expert team

For every top-level invocation, use a RouterOS/networking specialist and an independent management-access/recovery verifier, with the primary agent as manager and sole executor. Read and follow [references/expert-team.md](references/expert-team.md) before planning the work. Reuse one team across related skills and follow-ups; an assigned child reviewer must not recursively spawn a team. Disclose unavailable delegation rather than claiming an independent review.

## Inspect first

Read-only diagnosis needs no backup, rollback scheduler or router writes. Batch independent, bounded reads in one SSH connection when syntax is known. Start with identity, resource/version and the relevant subsystem; avoid full exports for a narrow question.

```powershell
& "<skill_dir>/scripts/ros.ps1" -Router ROUTER_IP -User USER -Port 22 -Cmd '/system resource print'
& "<skill_dir>/scripts/ros.ps1" -Router ROUTER_IP -User USER -Port 22 -Cmd '@C:/path/to/work/probe.rsc'
```

Use key/agent authentication when available. Verify the router host-key fingerprint through a trusted channel and enroll it in OpenSSH known_hosts before first contact. The helper requires an existing verified key. For supplied password authentication, use `MIKROTIK_PASS` in the process environment rather than putting secrets in command lines; the helper scopes askpass to the SSH child. Existing `-Pass` calls remain compatible but command-line secrets are discouraged. `-DryRun` shows the request without connecting and omits the authentication password. `-TimeoutSec` bounds connection setup; `-CommandTimeoutSec` bounds the whole command (default 60 seconds). A timeout does not prove the remote command failed.

Probe exact RouterOS version, board and installed packages before feature-specific syntax. Check the current topology and management route even for a previously seen router. Read [references/version-and-diagnostics.md](references/version-and-diagnostics.md) for common traps and subsystem probes. An explicitly selected private inventory may be supplied separately via `MIKROTIK_INVENTORY_FILE` or `~/.config/ai-skills/private/mikrotik/local-routers.md`. Read only the relevant target and verify live state. Keep deployment inventories outside the public catalog.

## Decide from evidence

For a diagnosis, state observed facts, a ranked hypothesis and the smallest probe that can distinguish causes. For a change, identify the exact objects, current values, intended values, dependency/order effects, validation and inverse commands. Never use displayed row numbers across reads. Resolve IDs by precise properties and verify the expected match count before `set`, `disable` or `remove`.

Use the required team for diagnosis and changes alike. Give reviewers the detected RouterOS version, relevant state and proposed forward/inverse commands. Obtain their plan review before configuration writes; the primary manager resolves disagreements using current evidence. Scale the depth of review to the risk while preserving the user's request for actual independent participants.

## Change with recovery prepared

Before any configuration change, read [references/change-safety.md](references/change-safety.md). Save and verify an on-router binary backup plus a text export, using a unique task tag. Check storage first, protect backup secrets and retain only this task's artifacts. A backup is a recovery artifact, not an automatic rollback mechanism.

Use actual RouterOS Safe Mode in a persistent interactive session for changes that could interrupt access. One-shot SSH calls and API calls do not maintain that session. If only one-shot execution is available, a risky change needs a separately validated rollback and recovery path before it is applied. Do not label a scheduler “Safe Mode” or assume a scheduled backup restore will run unattended.

Apply one uncertain/dependent change at a time, then inspect router output, read back configuration and test the affected traffic. Use stable IDs, explicit counts and short useful comments on created objects. Prefer disabling an obsolete item first when a reversible transition fits the task. Preserve firewall order, VLAN management reachability and existing failover behavior.

Honor existing authorization for the requested change. Obtain missing authorization before additional reboot/reset/restore, broad removals, credential replacement or downtime outside that scope. An approved recovery plan can already include rollback; do not seek permission again during its execution.

## Verify and finish

Check both the changed feature and continued management access. Router-originated ping alone does not prove client traffic, DNS, NAT or VLAN forwarding. Inspect relevant logs using `topics` (not a fabricated `severity` property). Bound all monitoring commands and do not flush connections or reboot to “test” without justification and authorization.

After verified success, check that task recovery timers are disarmed. Schedule cleanup only when the exact backup/export files, scheduler and retention interval are authorized. Use the verified router clock and supported date syntax. Read back `next-run` and report any scheduling failure. Do not remove recovery protection while the outcome remains uncertain.

Report what changed and why, observable verification, remaining uncertainty, backup names, protection status and cleanup timing. For read-only work, report findings and next action. Store only confirmed reusable lessons, tagged by version/device when specific; never store credentials or turn one past observation into a universal rule.

## API fallback

SSH is preferred for CLI syntax and scripts. `scripts/ros-api.js` supports modern RouterOS API login (6.43+) and defaults to verified TLS on port 8729. Use `--ca=FILE` for a private CA. Plain API on 8728 requires an explicit `--allow-insecure` and a user-approved trusted transport. Never silently downgrade TLS or expose a management service to make the helper work. See [references/version-and-diagnostics.md](references/version-and-diagnostics.md) for invocation and limitations.
