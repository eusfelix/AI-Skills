# Storage diagnosis and design

Trace the selected guest volume to its actual backend/device/export. Inspect storage node restrictions, supported content, availability, capacity and snapshots. Setting `shared` is a configuration assertion; it does not replicate data. Do not assume local ZFS or LVM-thin is shared across nodes. Check both payload capacity and metadata/reservation constraints before creating, moving or extending volumes.

| Backend | Discriminating observations | Decision constraints |
|---|---|---|
| ZFS | `zpool status -v`; bounded `zpool iostat`; `zfs list`; selected dataset properties, snapshots and reservations; device health | Map stable disk identities and vdev redundancy before replacement. Preserve evidence of read/write/checksum errors. No forced import, pool destruction, topology rewrite or disabling sync as an automatic fix. Snapshot/replication age and independent backups determine recovery options. |
| LVM-thin | `pvs`, `vgs`; `lvs -a -o lv_name,vg_name,lv_size,segtype,data_percent,metadata_percent`; free extents, backing devices | Thin data and metadata exhaustion are separate failure modes. Check supported extension path and free extents before any extension; no filesystem growth assumption for a raw guest block volume. Never remove a thin pool or repair it online as generic cleanup. |
| Ceph | `ceph -s`, `ceph health detail`, `ceph df`, `ceph osd tree`, relevant pool/PG state and versions | PVE quorum and Ceph MON quorum differ. Check replicas, failure domains, `size/min_size`, full thresholds, recovery headroom and client impact. Do not lower replica safety or mark data lost merely to clear health warnings. Check installed safe-to-stop/destroy mechanisms and their result before specific maintenance. |
| NFS/CIFS/iSCSI or external storage | selected mount/session/export, server reachability, latency, credentials redacted, actual path backing | A mountpoint directory can exist while the intended mount is absent. Confirm the backing mount before accepting writes there. Coordinate ownership with external storage administrators. |

For full storage, identify which layer is full and rank reversible relief options. Read-only observations can still be expensive; avoid broad recursive scans on overloaded pools. Never manually delete PBS chunks, LVM metadata or guessed guest disks. Retention changes must preserve the requested recovery history.

For provisioning, size for failures, rebuilds, snapshots and guest growth, not just today's allocated bytes. Simulate placement and capacity on paper before touching disks. Device wipes require explicit target identity and task authorization, independent review and verified backups of anything retained.

Sources: [PVE storage model](https://github.com/proxmox/pve-docs/blob/master/pvesm.adoc), [ZFS](https://github.com/proxmox/pve-docs/blob/master/local-zfs.adoc), [LVM-thin](https://github.com/proxmox/pve-docs/blob/master/pve-storage-lvmthin.adoc), [PVE Ceph](https://github.com/proxmox/pve-docs/blob/master/pveceph.adoc). Reviewed 2026-10-15; check installed backend features.
