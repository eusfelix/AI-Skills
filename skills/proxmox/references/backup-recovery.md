# Backup and recovery evidence

Start with the recovery objective: which guest/data, acceptable data loss, recovery time and application consistency. Inspect latest successful job and errors, included/excluded disks and LXC mounts, snapshot/stop/suspend mode, guest-agent or application hooks, storage dependency and encryption-key availability. A configuration copy alone cannot restore guest data.

PBS verification checks stored backup integrity; a successful verify job does not establish application consistency, key availability or recovery time. Use both recurring verification and a representative restore test. Confirm PBS datastore, namespace, backup group/snapshot and ownership; identically numbered guests from different sources need careful separation. Keep credentials and encryption material out of reports and ordinary configuration backups.

For a restore test, choose an unused guest ID and sufficient target storage. Keep the original intact. Restore into an isolated network with original NICs disconnected or mapped safely before first boot; prevent duplicate IP/MAC, hostname/domain identity, cluster membership and scheduled outbound effects. Do not boot a production clone on the production bridge merely to check it.

Verify restore task completion, disk/mount coverage, decryption, guest boot, files and application consistency. Validate a representative application transaction only inside the agreed test scope. Record restore duration, backup timestamp, evidence and gaps. Cleanup only the confirmed test resources after useful evidence is preserved; do not extend that cleanup to the source backup.

For host disaster recovery, separately inventory host networking, storage identity, cluster membership, external credentials/keys and boot configuration. Restoring `/etc/pve` blindly over another cluster can create conflicting identities. Define reinstallation/rejoin and guest recovery order from exact topology, with dependencies and independent access.

For retention, preview the specific namespace/group policy and consider protected snapshots, sync/deletion behavior and compliance requirements supplied by the user. PBS pruning removes snapshot references; garbage collection reclaims eligible unreferenced chunks later. No manual chunk deletion or assumption that prune immediately frees disk space. Maintain space headroom so verification, backup and recovery remain possible.

Sources: [PVE vzdump](https://github.com/proxmox/pve-docs/blob/master/vzdump.adoc), [PBS maintenance](https://pbs.proxmox.com/docs/maintenance.html), [PBS client and encryption](https://pbs.proxmox.com/docs/backup-client.html). Reviewed 2026-10-15; verify current options for the installed versions.
