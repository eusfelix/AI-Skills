# Shared incident playbook

Put symptoms on a UTC timeline. Compare an affected workload and a healthy control sharing exactly one dependency. Note what changed before the first error. Capture bounded evidence before changing system state.

| Symptom | Evidence and next decision |
| --- | --- |
| GUI marks several nodes unknown | Compare management API, node-local guest status, corosync membership and storage paths. Distinguish stale telemetry from a partition. Do not start another writer. |
| HA guest missing after node failure | Reconcile authoritative membership, fencing outcome, HA resource state and last known owner. A missing ping or expired session cannot prove the old instance is off. |
| Multiple guests pause during backups | Correlate guest latency, node I/O pressure, backup job phases, replication overlap and backend latency. Check a guest on a different pool before assuming the guest OS is at fault. |
| Ceph reports a warning while PVE is quorate | On the correct cluster use bounded status reads such as `ceph -s`, `ceph health detail`, `ceph osd tree` and `ceph df`. Determine PG availability, recovery progress and which failure domain would leave with the host. A MON majority and data availability are separate checks. |
| Replication job is green but stale | Compare latest successful sync timestamp, guest writes, active target, direction and required recovery point. Verify task state after migration. Replication propagates accidental changes too. |
| Backup job is green but coverage fell | Compare expected guest IDs and disk inclusion with actual backup groups and fresh points. Check namespaces, encryption-key availability, verification, sync and restore results. Examine LXC bind mounts separately. |
| Storage appears full despite free pool space | Check guest filesystem, inodes, quotas, thin data and metadata, snapshots, reservations, replication and backend limits. Do not start an unplanned full copy onto the same stressed pool. |

For a cross-cluster outage trace shared DNS, identity, network, power and backup infrastructure. Prioritize a dependency that explains both the failures and healthy controls. For each intervention record the predicted change, stopping threshold, owner and test interval. Do not reboot a second node while the first remains unresolved.

Return immediate impact, affected and unknown workloads, confirmed evidence, recovery blockers and next safe observation. After recovery review remaining replica deficits, suspended jobs and stale alarms.

[Ceph health checks](https://docs.ceph.com/en/latest/rados/operations/health-checks/) · [PBS maintenance](https://pbs.proxmox.com/docs/maintenance.html) · [PVE storage](https://github.com/proxmox/pve-docs/blob/master/pvesm.adoc)
