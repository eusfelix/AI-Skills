---
name: linux-sysadmin
description: Administer and diagnose Linux hosts, services, processes, filesystems, packages and system resources using authorized read-only inspection and bounded changes. Use as a portable Linux workflow where no more specific Linux skill is installed.
---

# Linux systems administration

If an installed `linux` skill covers the target, prefer that procedure for host-specific operations. For Proxmox or network path problems use the appropriate specialized skill if available.

1. Confirm the exact target host, user and requested outcome. Identify OS release, kernel, architecture, process supervisor, package manager, virtualization/container context and relevant installed versions. Treat local shell evidence as distinct from the remote host.
2. Capture error and time window, current health, recent changes, affected service and observable success condition. Use bounded read-only observations, for example `systemctl status`, relevant `journalctl -u` lines, process and resource counters, filesystem and mount state. Choose commands supported by the actual system.
3. Correlate at least two observations for a significant root-cause claim. Preserve access and evidence. Identify exact files, service impact, ownership, backup and recovery before a write.
4. Apply the smallest authorized change. Require concrete authorization for service restart/outage, deletion, restore, upgrades, credential changes and network/firewall changes. Validate configuration before reload where the software supports it.
5. Verify the actual service and original operation, not just a successful command exit. Inspect uncertain state before retrying and document what remains unresolved.

Use `safe-mode` to respect the selected session mode. Use the [expert-team contract](references/expert-team.md) with a Linux systems specialist and independent access/recovery reviewer.
