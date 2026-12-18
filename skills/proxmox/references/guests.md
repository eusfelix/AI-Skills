# Guest lifecycle and migration

Resolve guest type and current node before using `qm` or `pct`. Read the complete selected guest configuration, pending changes, running state, locks/tasks and HA ownership. For a create/clone, check cluster-wide ID availability and intended storage/network before allocating; recheck on conflict. Include EFI/TPM state, cloud-init, boot order, guest agent, NIC/MAC and external identity in the plan.

For VMs, examine CPU model compatibility, machine type, disk/controller/cache semantics and local PCI/USB passthrough. Preserve data consistency; do not disable fsync, barriers or safe cache behavior as a generic performance tweak. Distinguish QEMU process availability, guest boot and application readiness.

For LXC, identify privileged/unprivileged mode, UID/GID mappings, capabilities and mount types. Bind and device mount contents are outside vzdump guest data coverage. Inventory them separately. Diagnose ownership mappings before changing permissions; do not convert a container to privileged or expose host system directories to bypass a permission error. Treat host kernel changes as affecting all containers.

For migration, compare source and destination versions, CPU/vendor/features, memory headroom, bridge/VLAN/SDN equivalence, storage availability/capacity, local resources and replication/HA state. Local disks require an actual disk-transfer plan; a matching storage ID does not prove shared bytes. Confirm the installed migration schema and direction support. Running LXC relocation can require downtime; never promise VM-style live migration for containers. Passthrough can block live migration.

Choose online, offline or backup/restore based on these constraints and agreed outage. Estimate transfer and convergence impact; protect corosync from saturation. Afterward verify current ownership, volumes, guest networking and application health; only then consider source cleanup. Do not delete a disk merely because it is labeled unused before checking ownership and recoverability.

Sources: [VM administration and migration](https://github.com/proxmox/pve-docs/blob/master/qm.adoc), [Container administration](https://github.com/proxmox/pve-docs/blob/master/pct.adoc). Reviewed 2026-10-15; upstream master can describe features absent from the installed release.
