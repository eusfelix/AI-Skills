# Storage, packages and recovery

## Map the object before touching it

Read mount and block relationships with available tools such as `findmnt`, `lsblk` with explicit columns, `df -hT`, `df -i`, LVM reporting and `/proc/mdstat`. Use UUID/serial, filesystem, mount and consumer to confirm identity; `/dev/sdX` order can change. A VM's virtual disk is not proof of physical disk health. Inspect SMART/NVMe information only at the layer exposing it; do not start long tests on a failing or busy device merely to collect evidence.

Distinguish blocks, inodes, quotas, thin-pool metadata/data exhaustion, snapshots, reserved space, deleted-open files and application retention. Start path-specific usage checks on the implicated filesystem; broad recursive scans can worsen I/O. Never unlink unknown files, truncate active database files, wipe logs/evidence or delete snapshots without identifying owner, retention and recovery dependence.

On errors identify filesystem and underlying LVM/RAID/multipath/encryption/ZFS layers, kernel errors and backup status first. Read health summaries conditionally: `pvs`/`vgs`/`lvs`, `mdadm --detail`, `zpool status`/`zpool list`/`zfs list` where installed and authorized. Degraded redundancy, checksum errors and a failed device are different conditions. ZFS redundancy is not backup. A scrub/resilver adds load and is a write-like operational action, not passive discovery.

Filesystem repair, `mkfs`, `wipefs`, partitioning, `mdadm --create`, forced assembly/import, LVM removal/reduction, pool destruction and bootloader writes require a specific recovery plan and exact target. Never prescribe `fsck -y`, `xfs_repair -L` or `zpool import -f` as generic fixes. Check filesystem-specific offline/online rules and protect data before repair; unreadable media may need imaging/professional recovery before more reads. Stop escalating repair attempts when evidence suggests physical failure. Do not mount a recovery target read-write merely to inspect it.

## Updates that can actually be recovered

Detect distribution/release, package manager, repository origin/signatures, holds/pins, locks, free space including `/boot`, interrupted transactions and boot environment. Immutable/transactional systems require their native mechanism. Do not combine an incident repair with a distribution upgrade. Preview package removals and changed dependencies where the installed tool supports it; simulation is incomplete and does not guarantee a later transaction.

Do not delete package locks or kill the package manager without verifying the owning process and transaction state. Do not mix repositories/releases or download arbitrary repair packages. Read release-specific upgrade notes for major upgrades and verify backup, recovery console, bootable fallback kernel, application compatibility and maintenance impact.

A filesystem/VM snapshot may be crash-consistent and may exclude disks, databases or external services. Establish an application-consistent restore path where required. Package downgrade or DNF history undo is not a universal rollback, particularly for kernel, libc, policy and migrations. After change verify package database consistency, intended versions, daemon/application behavior, failed units and pending reboot requirements using distro-supported checks. Reboot only within the authorized scope; validate the running kernel, mounts and application from a new connection afterward. If reboot/restore was not exercised, report that limit.

For a boot failure distinguish firmware/bootloader, kernel/initramfs, root filesystem and userspace failures using console/rescue evidence. Never regenerate initramfs or reinstall GRUB against a guessed root, ESP, kernel or BIOS/UEFI mode. In chroot recovery identify bind mounts and target ownership; cleanup must target only resources created by this operation.

Official sources checked 2026-10-15:

- [Debian release upgrade notes](https://www.debian.org/releases/stable/release-notes/upgrading.en.html): use the notes for the actual source/target release, backup, space and recovery requirements.
- [RHEL DNF administration](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html-single/managing_software_with_the_dnf_tool/index): update planning and limits of history rollback.
- [OpenZFS zpool status manual](https://openzfs.github.io/openzfs-docs/man/master/8/zpool-status.8.html): pool health evidence; check installed ZFS options.
