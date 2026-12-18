# Updates, services, boot and performance

## Update or boot failure

1. Identify the exact KB, release, servicing channel, error code, timestamp and phase: detection, download, staging, installation, reboot or rollback. Compare the current build with the target update and known issues. A single hotfix list may omit components or superseding packages.
2. Check update ownership, deployment ring, maintenance window, prerequisites, free space on relevant partitions, connectivity to the configured source, reboot state and previous failures. Separate a managed deferral from a broken client. Review Windows Update and servicing records around the first failure.
3. Distinguish component store corruption from protected system-file damage, driver or firmware failures and an incompatible application. Use diagnostics appropriate to the release. DISM repair and SFC repair can change files. Verify a compatible repair source and recovery plan first. Avoid deleting update caches, pending servicing records or registry keys as a generic reset.
4. For an unbootable system establish console access, encryption recovery availability, boot mode, actual offline volume letters and last known working state. Do not expose recovery keys. A hypervisor snapshot alone does not restore all external application or directory state.
5. After an approved change verify the running build, new event sequence, required services, user login, application checks and pending restarts. Roll back only using a supported path for that specific update. Record any time-limited exceptions.

## Service or scheduled task

Select one real service name in place of SERVICE. Avoid dumping service command lines, task arguments or secrets.

```powershell
Get-Service -Name 'SERVICE' | Select-Object Name, Status, ServicesDependedOn, DependentServices
Get-CimInstance Win32_Service -Filter "Name='SERVICE'" | Select-Object Name, StartMode, State, ExitCode, ProcessId
```

Compare account rights, dependency start order, executable and data path access, working directory, certificates, port conflicts and recent policy changes. For scheduled tasks compare last result, actual trigger, missed starts, overlapping instances, run context and user profile. A success code without the intended artifact or transaction is insufficient. Verify the workload without replaying a charge, mail job or destructive script.

## Slow system

Compare a normal interval with the failure using the same sample rate. Separate CPU saturation from one hot thread, memory commit and paging from file cache, and disk latency from low free space. Compare storage wait with queue length and workload mix. For virtual machines correlate guest evidence with host contention, throttling and shared storage. Use localized performance-counter names and confirm installed providers before collecting bounded samples. A single Task Manager screenshot cannot establish a trend.

[Windows Update logs](https://learn.microsoft.com/en-us/windows/deployment/update/windows-update-logs) · [Repair source](https://learn.microsoft.com/en-us/windows-hardware/manufacture/desktop/configure-a-windows-repair-source) · [BitLocker recovery](https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/recovery-overview) · [Get-Service](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-service)
