---
name: linux
description: "Diagnose Linux kernel panic, failed boot, cgroup memory kills, I/O stalls, disk errors, storage layers and difficult SSH or package recovery. „Serverul Linux nu mai pornește după actualizarea de kernel.” For routine service status, package inventory and free space use linux-sysadmin."
---

# Advanced Linux administration

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

For a matching case, see [Distinguish a local memory limit from a host-wide kill](references/advanced.md).

**A write succeeds on the host but fails in a service.** Compare how the same path resolves inside the unit's mount namespace and on the host. Check the service identity, mount flags, bind mappings and sandbox write paths. Distinguish read-only filesystem errors from permission denials and storage exhaustion. A host-side administrator write proves little about the service context. Verify the narrow fix through the original application path.

## Match the symptom to the layer

| Symptom | Compare | What changes the plan |
| --- | --- | --- |
| High load, CPU mostly idle | Runnable versus blocked tasks, I/O latency and pressure over the same interval | A blocked mount calls for dependency checks before CPU tuning |
| Process killed with free RAM | Kernel events, cgroup memory limits and OOM counters near the event | A container limit can bind before host RAM runs out |
| Space usage disagrees | Mount namespace, open deleted files, snapshots, inodes and quota | Locate the retained allocation before deleting data |
| Access fails after policy change | Current session, second login, effective config and independent console | Preserve a working session until a new connection succeeds |

Example. A worker dies every minute. Match PID and service restart timestamps to cgroup counters over two intervals. If the counter never changes and the unit logs an application exit, inspect the application failure before changing memory limits.

## Safe mode for sensitive decisions

Use `safe-mode` alongside this skill to respect the user's selected Safe Mode or Automatic Mode for the session. Follow applicable runtime permissions and verify technical outcomes.

Solve the observed failure, preserve access and data, and prove the requested outcome. Use the user's language. Favor a small, evidence-based change over a broad tuning or hardening sweep.

## Expert team on every invocation

Read [references/expert-team.md](references/expert-team.md). The coordinating agent is manager and final judge. Reuse and rebrief the existing task team across related skills and follow-ups. For a new top-level objective, delegate to a **Linux systems specialist** for diagnosis/implementation options and an independent **security and recovery reviewer** for privilege, data integrity, access and rollback. Give both the actual environment and evidence; use parallel read-only analysis, then one manager-controlled writer. Add a storage, performance or networking specialty when the issue crosses that boundary, reusing existing participants where appropriate. An assigned child reviewer performs its role without recursively spawning another team. A team must be real: if delegation is unavailable, disclose it and perform the two review passes yourself without claiming independent expert validation.

## Establish where the work runs

For local Linux-only commands on a Windows or macOS workstation with Docker available, prefer the `openterminal` skill: it bootstraps an owned Docker environment, runs a bounded job and stops the container afterward. Reuse this task's expert team. Use it for local scripts/builds/transforms, not as a substitute for SSH to the specified remote server. Container kernel, systemd, disk and network observations describe the Docker environment, not the desktop host, VPN endpoint or Proxmox/Linux target. Keep files explicit and export deliverables before disposable-container removal.

1. Confirm target hostname/address, user, connection and authorized objective. Reuse supplied details; do useful read-only discovery before asking for missing facts. Local Windows, WSL, macOS or unrelated Linux output is not remote server evidence. Never connect to an inferred host or collect unrelated machines.
2. Read `/etc/os-release` as data; record `ID`, `VERSION_ID`, `ID_LIKE`, kernel, architecture, effective privileges, PID 1/init and relevant installed tool versions. Verify vendor documentation for that release before version-dependent changes. `ID_LIKE` is a clue, not proof of package compatibility. Discover the actual package manager and configured repositories; do not force APT commands onto RPM, Alpine, Arch or immutable hosts.
3. Identify bare metal, VM, container, WSL or chroot using available evidence such as `systemd-detect-virt`, PID 1, mount namespaces, cgroups and kernel strings. Record uncertainty. A container shares host resources and may lack systemd/capabilities; a VM is not permission to administer its hypervisor. Recognize Proxmox using installed packages/`pveversion`, then load the `proxmox` skill before touching host storage, bridges, firewall, kernel, cluster or VM/LXC lifecycle. Guest administration stays here.
4. Capture the symptom, time window/timezone, scope, recent change, current health and one observable success condition. Preserve relevant failure evidence before restarting or changing anything.

## Work from evidence to a bounded change

- Choose the relevant reference below, not a universal command dump. Missing command, permission denial, empty output and healthy state are distinct results. Log exit status; do not conceal errors with `|| true` and then call the check successful.
- Correlate at least two observations for a root-cause claim. Keep facts, hypotheses and unknowns separate. Compare counters over a bounded interval; a single cumulative count or old log message does not establish a current fault.
- Before a write, identify blast radius, exact files/resources, ownership/mode/ACL/security label, effective configuration, validation command and a workable recovery path. Save recoverable originals outside the discovery/config path with restrictive permissions. Do not copy credential material into chat or general reports.
- Use existing authorization. Routine scoped fixes need no extra approval. Ambiguous destructive requests require exact target and consequence clarification; do not expand “fix slow disk” into formatting, filesystem repair, RAID rebuild or volume removal.
- Apply one coherent change, validate it, and inspect actual state after errors/timeouts before retrying. A successful command exit or green service state alone is not application success. Revert a failed change when the verified recovery path is safe; report unresolved failure plainly.

## Load the relevant playbook

| Work | Reference and use |
|---|---|
| Service fails, logs, CPU/memory/I/O, cgroups | [services-performance.md](references/services-performance.md): isolate service/configuration, workload and resource limits |
| Disk full, filesystem errors, LVM/RAID/ZFS, boot/packages | [storage-updates.md](references/storage-updates.md): map layers and establish data/reboot recovery before writes |
| SSH, sudo, firewall, SELinux/AppArmor, automation | [access-automation.md](references/access-automation.md): preserve the management path and execution semantics |
| Cross-host DNS, route, VPN, MTU or packet loss | Load `network-diagnostics`; provide the Linux target, namespace and bounded evidence. Keep one manager and one writer across both skills. |

## Finish with proof

Report the target and environment, established cause (or remaining hypothesis), changes, exact verification outcome and material limitations. For changes requiring reboot or a fresh login, say whether those were actually tested. Name the real team and each review finding briefly. Never claim a backup restore, recovery boot, runtime delegation or remote operation that was not performed.
