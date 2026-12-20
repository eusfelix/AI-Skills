# Proxmox Backup Server operations

For planning, use supplied inventory and anonymized job summaries. For authorized live work, verify PBS identity, product version and local help. PVE and PBS have separate configuration, versions, ACLs and task histories. Never assume a green PVE backup task guarantees an independent usable copy.

## Trace one recovery point end to end

1. Map site and cluster → guest ID and included disks → PVE backup job and mode → PBS endpoint, datastore, namespace, group, owner, snapshot UTC → remote copy → actual restore target. Include physical hosts, file archives and separate application exports where applicable. Check exclusions, stopped guests, LXC bind/device mounts and databases requiring an application-aware backup.
2. Check the storage really backing the datastore, usable space, inodes, filesystem health, mount availability after reboot, metadata performance, redundancy, power protection and failure domain. Ensure the recovery path survives loss of the source cluster, its DNS, identity provider and primary storage. A VM hosting PBS on that same failed pool cannot be the only recovery option.
3. For many clusters use distinct namespaces and least-privilege identities. Check owner, effective ACLs, token scope, retention authority and TLS trust independently. Identical VMIDs from different clusters must not silently share a backup group. Plan separate protected copies of client encryption keys and test access away from the original node. Never paste keys into reports.
4. Verify the newest usable recovery point per workload, not just the newest job. Include snapshot time, local and remote verify times, failed or skipped snapshots, sync lag and last drill. Compute the data gap against the incident time using the consistent source point. Do not substitute job finish time.
5. For a restore follow [the isolated restore procedure](backup-recovery.md). Measure time to locate credentials and keys, provision a target, transfer, replay, validate and return service. Test both a small file and representative full workload. A readable file alone cannot prove application consistency.

## Operate without overwhelming the pool

| Observation | Evidence and decision |
| --- | --- |
| First backup slow, later runs fast | Compare source bytes read, changed blocks, chunk reuse, transferred bytes, CPU and wall time. A logical throughput above link speed may reflect reuse. Do not use it as restore bandwidth. |
| Backup completes but sync misses its window | Check direction, remote endpoint, group filters, namespace mapping and depth, last success, destination free space, bandwidth limits and competing tasks. Compare WAN bytes with actual elapsed time. |
| Prune ran but space is unchanged | Check snapshot protection, shared chunks, active writers, GC task result and pending removals. Prune removes references. GC accounts for referenced chunks and a safety interval. Never delete chunks manually. Keep all safety checks enabled. |
| Verify fails | Identify affected snapshots and hardware or filesystem errors. Preserve logs, prevent deletion of known-good copies, check independent replicas and test an isolated restore. Avoid overwriting evidence by automatically resyncing from an uncertain source. |
| Datastore nearly full | Check growth slope, actual physical free space, concurrent ingest, GC completion and metadata health. Avoid launching a large new backup or restore onto the same stressed store. Protect recovery objectives before freeing space. |

## Policy and capacity

- Stagger backups by source storage and destination. Budget concurrency for production latency, degraded arrays, remote sync and one urgent restore. Schedule verification and GC using measured durations. Verify that catch-up runs cannot collide indefinitely. Confirm the installed version's available bandwidth and concurrency controls.
- Preview a candidate retention policy against actual timestamps per group. Overlapping daily, weekly and monthly selections are not independent counts. Check protection flags, time zones, missing intervals and compliance. Compare the surviving points with recovery objectives before any deletion.
- Inspect sync direction, deletion propagation including `remove-vanished`, effective privileges and remote retention separately. Keep an independently controlled copy when required. An online mirror with propagated deletions can share the source's failure.
- Size from measured physical use after completed GC across representative cycles. Example: 12 TiB already used plus 80 GiB/day net growth for 30 days plus 1 TiB peak temporary demand requires 15.344 TiB before free-space margin. Keeping 20% of usable capacity free requires about 19.18 TiB usable. Recalculate for retention changes, a full reseed and new workloads. This example does not estimate raw disk redundancy.

[Storage](https://pbs.proxmox.com/docs/storage.html) · [ACLs](https://pbs.proxmox.com/docs/user-management.html) · [Sync](https://pbs.proxmox.com/docs/managing-remotes.html) · [Maintenance](https://pbs.proxmox.com/docs/maintenance.html) · [Client and encryption](https://pbs.proxmox.com/docs/backup-client.html) · [PBS command reference](https://pbs.proxmox.com/docs/command-syntax.html)
