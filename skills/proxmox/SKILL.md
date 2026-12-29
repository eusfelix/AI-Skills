---
name: proxmox
description: "Manage Proxmox VE (PVE) clusters and Proxmox Backup Server (PBS). Check node migration, VM/LXC, quorum, HA, disks, IOPS, ZFS, Ceph, LVM-thin, datastore sizing, sync, retention and restore speed. „Merge greu restaurarea din PBS” or „pot opri un nod?” Pair with backup-recovery for application consistency. For faults inside a guest use its OS skill."
---

# Proxmox Operations

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

From Windows, Linux or macOS use the authorized web UI, verified HTTPS API or SSH. Run node commands only on the identified PVE or PBS host. Resolve local upload paths separately from server storage IDs.

For a matching case, see [Prove evacuation feasibility and a PBS recovery path](references/advanced.md).

**A healthy PBS job still leaves a recovery gap.** Map every guest disk, mount point and external dependency to a recoverable source. Compare the current guest configuration with the actual backup manifest, including intentionally excluded volumes. Check the destination storage mapping, usable restore space and required keys separately. In an isolated restore verify a recent application record and its corresponding file on the expected volume. Boot alone cannot prove coverage.

The optional drain planning helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

For a blocked target assignment, [search eligible destinations offline](references/drain.md#find-a-candidate).

## Start with the requested scope

- For a plan or document-only task, use supplied facts, clearly labeled assumptions and synthetic examples. Do not log in, inspect infrastructure or run performance tests without live scope.
- Several hosts, clusters or maintenance windows — use [fleet operations](references/fleet.md). Group evidence by site and cluster before comparing nodes. Include inaccessible targets in the report.
- Evacuation or reboot — use the [maintenance procedure and offline capacity check](references/drain.md). A healthy dashboard does not establish that the remaining nodes can absorb the workloads.
- Shared incident — use [failure isolation](references/incidents.md). Determine the common dependency before changing individual guests.

Treat the official links in each branch as starting points. Check the installed version, local help, relevant API schema and current state. When the evidence conflicts, record the discrepancy and resolve the version or topology difference before mutation.

## Resolve ownership before recovery

| Symptom | First evidence | Hold point |
| --- | --- | --- |
| Guest locked after migration | Source and destination tasks, final status, current owner and HA state | Unknown writer or live task blocks unlock and duplicate start |
| Guest freezes during backup | Correlated storage latency, backup phase and guest logs | Avoid stacking further backup work on a saturated pool |
| Pool shows free space but writes fail | Actual backing volume, thin metadata, quota, snapshots and storage health | Identify the exhausted layer before expansion or cleanup |
| Restore job reports success | New guest ID, isolated network, mapped disks and application records | Verify the workload before any production cutover |

Example. A web request to start a VM timed out. Find the corresponding task ID, check completion and inspect guest status on the owning node before repeating the action. Validate the service through its intended client path.

## Safe mode for sensitive decisions

Use `safe-mode` alongside this skill to respect the user's selected Safe Mode or Automatic Mode for the session. Follow applicable runtime permissions and verify technical outcomes.

Turn observed platform state into the smallest justified change and prove the workload outcome. Work in the user's language. A dashboard turning green is evidence, not the whole acceptance test.

## Required expert team on every invocation

Apply [the expert-team contract](references/expert-team.md) for every top-level objective. The main agent is manager, sole operator and final judge. Reuse and rebrief an existing task team across related skills and follow-ups. When creating a new team, assign two separate children: **virtualization/storage expert** (guest configuration, storage, capacity, backup consistency) and **cluster/network/recovery reviewer** (quorum, fencing, connectivity, failure domains, reversibility). In OpenCode v2 use two `general` subagents with these role prompts; use the actual equivalent delegation tool elsewhere. If already acting as an assigned child reviewer, perform that role directly without creating another team. Children inspect evidence and challenge the plan; they must not recursively delegate or mutate infrastructure. If delegation is unavailable, disclose that fact and perform both reviews directly without claiming a real team ran.

## Establish the operating envelope

1. Resolve the requested result, exact host/cluster and guest IDs, permitted effects, outage tolerance and access already supplied. Do not ask again for known facts. A diagnosis request authorizes bounded observation, not host reconfiguration.
2. Read [discovery](references/discovery.md). Detect PVE versus PBS, exact packages/kernel, topology, storage and ownership before choosing version-dependent commands. Distinguish missing privileges/tools from a negative finding. Do not scan all guests or collect credentials when a narrower query answers the question.
3. State the strongest hypothesis, evidence for it, and the next discriminating check. Batch independent read-only checks; serialize dependent changes. Correlate time, guest/node IDs and task logs. Avoid long diagnostics that add load to a failing storage system.
4. Load only the branch needed:

| Task | Reference |
|---|---|
| VM/LXC lifecycle, passthrough, migration, performance | [Guests](references/guests.md) |
| Disk choice, redundancy, controller, cache and replacement | [Disk design](references/disks.md) |
| Slow guests, backup or restore throughput, latency, IOPS, benchmarks | [Performance](references/performance.md) |
| Proxmox Backup Server configuration, namespaces, sync, GC, retention | [PBS operations](references/pbs.md) |
| ZFS, LVM-thin, Ceph, full or unavailable storage | [Storage](references/storage.md) |
| HA, quorum, nodes, bridges, VLANs, bonds, firewall | [Cluster and network](references/cluster-network.md) |
| PBS, vzdump, backup coverage, restore and retention | [Backup and recovery](references/backup-recovery.md) |
| API automation, task completion, patches and upgrades | [API and upgrades](references/api-upgrades.md) |

## Change invariants

- Use verified identities and current configuration, including pending changes. Protect the management path with a tested console or independent recovery route before a change that can remove it. A second SSH connection over the same bridge is not an independent route.
- Before mutation record the target, before-state, dependencies, workload impact, validation, recovery action and trigger. Preserve relevant configuration securely. A snapshot on the affected pool is not an independent backup; snapshots cannot reverse every disk, storage or cluster operation.
- Proceed within the user's existing authorization. If a needed effect is outside it, finish a concrete reviewed plan and ask only for that effect. Never treat expert agreement as permission. Unknown quorum, writer ownership, device identity or recoverability blocks the dependent mutation, while observation continues.
- Do not force quorum, remove locks, disable fencing, mount/import shared writable storage on a second host, or start a duplicate guest as generic recovery. Reachability failure does not establish that a node is powered off. Do not offer destructive recovery commands before the specific state and recovery procedure are independently checked.
- Make one coherent change at a time. On uncertain write outcomes, inspect task and resource state before retrying. Preserve task logs and failure evidence; do not restart multiple services or hosts to erase symptoms.

## Completion

Verify task termination, final configuration and guest/application behavior from the relevant path; recheck quorum, storage and management access when touched. Report observed cause or remaining hypotheses, exact changes, evidence, recovery location, any remaining degraded state and the expert review outcome. Separate a reviewed plan, a completed task, a verified restore and an untested assumption. Never claim a live check from an offline fixture or say a backup is recoverable solely because its job succeeded.
