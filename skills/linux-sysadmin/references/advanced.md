# Explain why disk usage and directory totals disagree

A service reports “no space” while its visible files look small. Start from the exact failing path and identity.

- Resolve the backing mount in the service's namespace. Match filesystem, unit and time for free blocks, free inodes and directory totals. Check applicable quotas and permissions.
- Free blocks with no inodes suggests many small files. A user-only failure suggests a quota, reserved capacity or access issue. A read-only filesystem needs its own diagnosis.
- High allocated space and low visible totals can reflect deleted files still held open, hidden mount contents, snapshots or inaccessible paths. Bound any directory walk to the affected filesystem and account for read errors.
- For open deleted files, identify the owning service and how it safely reopens logs. Do not truncate arbitrary descriptors, remove live database files or assume deleting the pathname again can help.

After authorized remediation compare the same filesystem counters and verify the service can perform its normal write. Escalate storage errors or repeated remounts to the deeper Linux recovery workflow.
