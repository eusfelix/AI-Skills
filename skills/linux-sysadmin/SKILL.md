---
name: linux-sysadmin
description: "Use for everyday work on one Linux host. Check systemd service status and logs, free disk space, installed packages and routine maintenance. „Verifică spațiul liber și serviciile oprite pe server.” For kernel, boot or storage recovery use linux. For repeatable fleet configuration use ansible."
---

# Linux systems administration

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

From Windows, Linux or macOS, run Linux probes in an authorized session on the target. Confirm the hostname and init system first. A local WSL distribution, VM or container is a separate target.

For a matching case, see [Explain why disk usage and directory totals disagree](references/advanced.md).

**When systemctl cannot reach a bus.** Identify PID 1 from the target environment, for example with `ps -p 1 -o comm=` where supported. For OpenRC check `rc-service NAME status` after confirming the service name. For a single-process container check entrypoint, exit history and health in its actual supervisor. Verify the user-facing check before proposing a restart. A missing bus alone does not establish a service outage.

## Routine service check

Run only the needed reads on the selected host. Substitute a verified unit and an absolute application data path. These examples assume a systemd host.

```sh
systemctl show UNIT -p LoadState -p ActiveState -p SubState -p Result -p NRestarts
journalctl -u UNIT --since "-15 minutes" -n 60 --no-pager
df -hP /path/to/data
df -iP /path/to/data
```

- Unit missing → confirm service name, supervisor and deployment type. In a container check the actual entrypoint and container logs.
- Active but unavailable → inspect the listener and request path. Compare local health with a real client response before considering a restart.
- Writes fail despite free bytes → check inode usage, quota, mount options and effective user access. Preserve files until you identify their owner and retention policy.

For a routine maintenance report give host, relevant versions, current state, anomaly, next safe action and client-visible check. Escalate advanced Linux internals to the specialist workflow.

## Maintenance sequence

For kernel, cgroup or storage recovery, use `linux` if available. For Proxmox or network path problems use the appropriate specialized skill if available.

1. Confirm the exact target host, user and requested outcome. Identify OS release, kernel, architecture, process supervisor, package manager, virtualization/container context and relevant installed versions. Treat local shell evidence as distinct from the remote host.
2. Capture error and time window, current health, recent changes, affected service and observable success condition. Use bounded read-only observations, for example `systemctl status`, relevant `journalctl -u` lines, process and resource counters, filesystem and mount state. Choose commands supported by the actual system.
3. Correlate at least two observations for a significant root-cause claim. Preserve access and evidence. Identify exact files, service impact, ownership, backup and recovery before a write.
4. Apply the smallest authorized change. Check whether the existing authorization covers any restart, outage, deletion, restore, upgrade, credential or firewall change. Ask only for missing scope. Validate configuration before reload where the software supports it.
5. Verify the actual service and original operation, not just a successful command exit. Inspect uncertain state before retrying and document what remains unresolved.

Use `safe-mode` to respect the selected session mode. Use the [expert-team contract](references/expert-team.md) with a Linux systems specialist and independent access/recovery reviewer.
