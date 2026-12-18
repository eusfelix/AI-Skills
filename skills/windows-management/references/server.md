# Windows Server, storage and fleet changes

Classify every node by edition, Core or Desktop, active roles, owner, downtime budget, redundancy and recovery route. Compare supported tools with the actual installation. Record unavailable nodes instead of treating them as compliant.

## Role checks

- **DNS and DHCP.** Identify the authoritative zone or scope, replication or failover configuration, interfaces, forwarders, reservations, leases and conflicting ownership. Compare an affected client with a working one. Never introduce a second active DHCP authority as a test.
- **File server.** Check actual share or DFS target, effective identity, share and NTFS access, open handles, quotas, storage health and backup coverage. Preserve ACL inheritance. Avoid recursive permission resets or disconnecting unrelated users.
- **IIS.** Map hostname, binding, certificate, site, app pool identity and runtime. Correlate status, substatus, event and application logs. Determine affected sites before any recycle. Prefer the narrowest justified change over a server-wide reset.
- **Hyper-V.** Verify VM owner, live migration compatibility, guest integration, CPU and RAM margins, virtual switch mapping, storage location, checkpoint chain and replica state. Plan sufficient merge space and time. Never remove differencing disks manually.
- **Failover cluster.** Check quorum and witness, ownership, CSV state, storage paths, active migrations and remaining capacity after each drain. Use supported cluster-aware procedures. Verify each role and client path before continuing.

When the FailoverClusters module is available and the local node is the verified cluster member, these reads can help identify ownership. Replace the role name. Treat resource and cluster names as private.

```powershell
Get-ClusterGroup -Name 'ROLE' | Select-Object Name, OwnerNode, State
Get-ClusterSharedVolume | Select-Object Name, OwnerNode, State
Get-ClusterQuorum | Select-Object QuorumType, QuorumResource
```

A CSV coordinator and the current application owner can differ. The volume list alone cannot establish whether a specific guest should own a disk. Identify the resource type and actual dependencies first.

## Storage

Map drive letter or mount folder to volume, partition, disk, Storage Spaces or hardware RAID, virtual disk, SAN or cluster resource. Confirm identity before relying on disk numbers. With the installed Windows Storage module, scope these examples to the relevant system:

```powershell
Get-Volume | Select-Object DriveLetter, FileSystem, HealthStatus, Size, SizeRemaining
Get-Disk | Select-Object Number, BusType, PartitionStyle, OperationalStatus, IsOffline, IsReadOnly, Size
```

Distinguish logical free space from pool capacity and redundancy. An offline shared disk may be intentionally owned elsewhere. Never initialize, format, bring online or run an intrusive repair solely because a disk appears offline or RAW. Check backups and encryption recovery first. Validate filesystem and application consistency independently.

## Fleet procedure

Build a per-role pilot group with the same policy and hardware constraints. Define abort criteria before rollout: role failing, loss of management access, degraded replication, latency above agreed threshold or recovery no longer available. Capture before-state and recovery evidence, drain one workload group, apply authorized changes, verify restart and role readiness, then return traffic. Record failed, skipped and unreachable machines separately. Handle domain controllers and clustered roles under their own recovery rules. Resume from observed state after a timeout.

[Server Manager](https://learn.microsoft.com/en-us/windows-server/administration/server-manager/server-manager) · [Hyper-V](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/overview) · [Cluster-aware updating](https://learn.microsoft.com/en-us/windows-server/failover-clustering/cluster-aware-updating) · [Disk-check behavior](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/chkdsk)
