# Disk selection, layout and replacement

## Start with the workload

Separate the boot path, VM disks, database logs, backup ingest, metadata, bulk archives and restore reads. Record capacity now and at horizon, block size, random/sequential mix, sync writes, peak concurrency, acceptable tail latency, recovery time and tolerated failures. Ask which failure domains must survive: drive, controller, enclosure, node, rack or site.

Map VM controller and cache → guest volume format → PVE storage plugin → pool or export → vdev, RAID set or OSD → controller, PCIe link, backplane and physical slot. Include PBS as a competing reader or writer where relevant. Check thin allocation, snapshot retention, discard propagation and encryption at each layer. Matching device names or capacities do not establish identity.

## Choose a topology by trade-off

| Workload | Evaluate | Verify before recommending |
| --- | --- | --- |
| Many random, latency-sensitive VM writes | Redundant enterprise SSD/NVMe, mirrored vdevs or equivalent | Sustained latency under mixed load, write endurance, power-loss protection, PCIe lane sharing, device and controller thermals |
| Capacity-oriented archives | Parity layouts with adequate redundancy and rebuild margin | Full-stripe versus small random I/O, degraded read performance, time to rebuild and available spare bays |
| PBS with many chunks | Fast redundant storage, metadata latency and adequate random IOPS | Verify, GC and restore windows under real contention. Large sequential bandwidth alone is insufficient. |
| Local thin storage | LVM-thin or ZFS with explicitly budgeted growth | Thin metadata, free extents, snapshots, reservations, replication limits and what happens if the host fails |
| Shared cluster storage | Ceph or a supported external backend | Replica placement, actual failure domains, data and recovery network capacity, client latency under one failure, operational staffing |

Example with eight nominal 4 TB devices and no hot spare. Four two-way mirrors provide roughly 16 TB before overhead. One eight-wide RAIDZ2 vdev has a nominal data budget of about 24 TB before overhead. Two failures in one mirror can lose the pool. RAIDZ2 tolerates any two device failures in that vdev. Neither figure includes metadata, padding, reservations, free-space headroom or TB-to-TiB conversion. Show the real workload and failure trade-off instead of choosing from capacity alone.

## Configuration decisions

- For ZFS prefer direct device visibility through a supported HBA. Avoid stacking ZFS over opaque hardware RAID. Review sector geometry and ashift before creation. Distinguish filesystem recordsize from zvol volblocksize. Model compression, rewrite amplification, snapshots and available RAM. Do not prescribe one block size for every workload.
- A separate log device targets synchronous write latency. It is not a general write cache. Evaluate durable low-latency devices and appropriate redundancy. L2ARC targets reads. A special allocation vdev can hold essential metadata and must be protected as part of the pool. Do not add one as a reversible experiment.
- For controller-backed RAID verify protected write cache and its battery/capacitor state, stripe layout, rebuild policy and recovery hardware. Check flush behavior through the VM stack. An unprotected write-back cache or disabled sync can trade durability for attractive numbers.
- Check rated DWPD or TBW against sustained physical writes and remaining service life. Distinguish host writes from NAND writes. Compare SMART or NVMe health trends, media errors, link resets, temperatures and wear with controller and kernel logs. CRC errors can indicate a path problem. A passing summary cannot rule out a failing disk.
- For virtual disks compare controller and guest driver support, queue depth, I/O threads, rate limits, cache policy and discard. Verify changes in a representative test guest and preserve a known boot path. Do not change several variables at once.

## Before replacing a drive

Match serial or WWN, slot, enclosure, pool membership, partition layout, boot role and current redundancy using independent evidence. Device names can change across reboot. Confirm replacement size in sectors, interface, firmware, spare status and bootloader or EFI replication requirements. Identify simultaneous faults and verify independent recovery first.

Use only the detected backend's release-specific replacement procedure. Stop on ambiguous identity, unavailable recovery, multiple faults beyond redundancy or an unexpected rebuild. Afterward verify resync or resilver completion, error counters, redundancy, boot paths, normal latency and backup completion. A newly online member is not proof of completed reconstruction.

[PVE ZFS guidance](https://github.com/proxmox/pve-docs/blob/master/local-zfs.adoc) · [OpenZFS concepts](https://openzfs.github.io/openzfs-docs/man/master/7/zpoolconcepts.7.html) · [PBS hardware recommendations](https://pbs.proxmox.com/docs/installation.html) · [PVE LVM-thin](https://github.com/proxmox/pve-docs/blob/master/pve-storage-lvmthin.adoc)
