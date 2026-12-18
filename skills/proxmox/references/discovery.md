# Discovery and evidence

Run on the intended system using an already authorized connection. These are observation examples, not a bulk script: choose relevant probes, check exit status, bound log windows, and redact tokens, ticket data and secrets. Do not install missing tools merely to diagnose.

| Question | Candidate read-only evidence |
|---|---|
| What product and version? | `pveversion -v` on PVE; `proxmox-backup-manager versions --verbose` on PBS; `uname -r`; `/etc/os-release` |
| Which machine? | `hostnamectl`; actual API node names and addresses; SSH host key or API certificate verified through a trusted channel |
| Which guests and tasks? | `qm list`, `pct list`; selected `qm config <VMID>` / `pct config <CTID>`; selected guest status and task log |
| Cluster state? | `pvecm status`, `pvecm nodes`, `ha-manager status`; relevant `journalctl` time window for corosync/HA, only on configured clusters |
| Storage mapping? | `pvesm status`; relevant entries from `/etc/pve/storage.cfg`; selected volume listing; `lsblk -o NAME,PATH,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL,SERIAL` where supported |
| Network owner? | `ip -br address`, `ip route`, `ip -d link`, `bridge vlan show`; selected bond information; `/etc/network/interfaces` plus included files and staged `interfaces.new` |
| Installed network/firewall stack? | `dpkg-query -W ifupdown2 pve-firewall proxmox-firewall`; active service status; configured backend; relevant generated rules without changing them |

A missing corosync configuration on a standalone host is different from failed quorum in a cluster. Inspect errors rather than suppressing them. PVE and PBS are different products with different API schemas and authorization headers. A PBS package version does not identify the PVE version backing it.

Build a compact map: node -> guest -> volume -> storage backend -> physical/failure domain, and management/guest/storage/corosync network paths. Show unknowns explicitly. Confirm which system owns configuration: PVE GUI/API, ifupdown2, SDN, storage plugin or external automation. Do not let a generic Linux edit fight the platform owner.

For performance capture a baseline and matching guest/host time window: CPU pressure and steal, host memory/swap/ballooning, storage latency/queueing, guest I/O and network errors. Compare like workloads; high CPU or ARC usage alone is not a root cause. Confirm available tools before suggesting `iostat` or `zpool`.

Sources: [PVE command and administration source index](https://github.com/proxmox/pve-docs/blob/master/pve-admin-guide.adoc), [PBS command syntax](https://pbs.proxmox.com/docs/command-syntax.html). Reviewed 2026-10-15; inspect installed help/schema for actual options.
