---
name: mikrotik
description: "Configure or diagnose MikroTik RouterOS when WinBox access breaks, bridge VLAN filtering drops traffic or WAN failover fails. Check NAT, firewall, VPN and queues over SSH or API from Windows, Linux or macOS. „Nu merge comutarea pe conexiunea de rezervă.” For an unknown device along a failing path use network-diagnostics."
---

# MikroTik RouterOS

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

For a matching case, see [Separate failover of new flows from existing sessions](references/advanced.md).

**The router is reachable but a VLAN client is isolated.** Trace one client MAC and VLAN ID from the ingress port to its intended destination. Compare intended and effective tagged and untagged membership, ingress PVID and learned forwarding entry. Include the bridge interface when the router terminates that VLAN. A working router-originated probe omits client ingress. Before a change prove an independent management path. Verify one allowed flow and one required isolation boundary from client endpoints.

Check Node.js 22+ for the JavaScript helpers and OpenSSH for the SSH path on the controller. A missing local helper dependency requires no RouterOS package change. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Trace a real client flow

Write the failing source, ingress port, VLAN, destination, protocol and expected egress. Separate traffic to the router from forwarded traffic and router-originated tests. Map bridge membership and tagging, selected routing table, filter order, translations and return path. Check which path is hardware-offloaded or accelerated before treating a quiet counter as proof.

Example. A guest receives DHCP but cannot reach HTTPS. Check gateway and DNS, then one fresh TCP connection from that guest. Compare forwarding and translation counters over the same interval, including return traffic. A router ping exercises a different path. Keep existing sessions intact while testing.

The catalog's Automatic Mode preference and RouterOS interactive Safe Mode serve different purposes. Keep device recovery protection for access-sensitive work.

## Safe mode for sensitive decisions

Use `safe-mode` alongside this skill to respect the user's selected Safe Mode or Automatic Mode for the session. Follow applicable runtime permissions and verify technical outcomes.

Resolve the user's concrete networking problem with the smallest verified change. Prefer SSH and the LAN management path. Use the target, username and authentication supplied for this task or the saved entry that fits this router. Never guess a target or default password. The shared SSH helper uses Node.js 22+ and OpenSSH on Windows, Linux and macOS. PowerShell is optional. The API helper needs only Node.js.

## Required expert team

For every top-level invocation, use a RouterOS/networking specialist and an independent management-access/recovery verifier, with the primary agent as manager and sole executor. Read and follow [references/expert-team.md](references/expert-team.md) before planning the work. Reuse one team across related skills and follow-ups; an assigned child reviewer must not recursively spawn a team. Disclose unavailable delegation rather than claiming an independent review.

## Inspect first

Read-only diagnosis needs no backup, rollback scheduler or router writes. Batch independent, bounded reads in one SSH connection when syntax is known. Start with identity, resource/version and the relevant subsystem; avoid full exports for a narrow question.

Verify the router host-key fingerprint through a trusted channel before enrollment. Use the existing verified OpenSSH known_hosts entry. Replace the placeholders and run from a private workspace in PowerShell, Bash or zsh.

```text
node "<skill_dir>/scripts/ssh.js" --router=ROUTER_IP --user=USER --dry-run '/system resource print'
node "<skill_dir>/scripts/ssh.js" --router=ROUTER_IP --user=USER '/system resource print'
node "<skill_dir>/scripts/ssh.js" --router=ROUTER_IP --user=USER '@work/probe.rsc'
```

- Prefer the agent or `--key=FILE`. For an alternate trusted host file use `--known-hosts=FILE`. Quote the entire argument when paths contain spaces. A dry run prints the command or file contents, so use only non-sensitive probes.
- For password login explicitly pass `--password-env` with `MIKROTIK_PASS` set for that process only. With a `secrets-vault` entry named `router` run `python -I -B "VAULT" run router.password:MIKROTIK_PASS -- node "<skill_dir>/scripts/ssh.js" --router=ROUTER_IP --user=USER --password-env '/system resource print'`, with the address and user shown by `list`. Use a current OpenSSH client with [forced askpass support](https://man.openbsd.org/ssh#SSH_ASKPASS_REQUIRE). On Linux and macOS the short-lived executable needs a private writable temporary location permitting execution. If unavailable, use key/agent authentication. Never put credentials into arguments, examples or history.
- Use `--port=22`, `--connect-timeout=10` and `--timeout=60` to adjust the port, setup and whole-command limits in seconds. A timeout leaves the remote outcome uncertain. Read back state before retrying.
- The optional PowerShell adapter still accepts `& "<skill_dir>/scripts/ros.ps1" -Router ROUTER_IP -User USER -Cmd '/system resource print' -DryRun`. It also reads MIKROTIK_PASS automatically. The shared Node CLI requires the explicit password switch.
- If Node is unavailable, an existing key and OpenSSH suffice for a bounded read. Use an outer execution deadline and `ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 USER@ROUTER_IP '/system resource print'`.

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
