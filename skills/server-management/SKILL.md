---
name: server-management
description: "Plan maintenance windows, rolling updates, capacity and availability across hosts. Check service dependencies and how to keep operating during an outage. „Cum facem mentenanță pe rând pe mai multe servere, fără întreruperi?” Pair with ansible for automated rollout or proxmox for VM placement."
---

# Server management

Separate the controller from each managed OS. Use SSH, an approved Windows management session or the provider console as appropriate. Confirm the target hostname before interpreting service, reboot or package state.

For a matching case, see [Size a maintenance wave against simultaneous failures](references/advanced.md).

For a proposed maintenance set, [simulate another host or zone loss offline](references/resilience.md).

Start with a service and its consumers. Bound the work to named environments and hosts. Build a minimal inventory from existing records and scoped observations.

| Target | Role and owner | Version and drift | Dependencies | Current health | Recovery path |
| --- | --- | --- | --- | --- | --- |
| Example node A | API replica | Older runtime | Database and queue | Serving requests | Prior artifact and drain route |

## Choose the operation

- **Audit** — Collect read-only facts with timestamps. Mark unreachable and unknown hosts separately. Compare against the actual approved baseline. Rank drift by effect on availability, data and maintenance deadlines.
- **Capacity** — Compare comparable peak windows for demand, saturation and latency. Identify the bottleneck and growth rate. Estimate headroom after losing the largest failure domain. Account for shared storage and load skew.
- **Change** — Use [rolling maintenance](references/rollout.md). Map traffic, writers, quorum, replication, jobs and management path before selecting a canary.
- **Outage** — Freeze unrelated rollout steps. Identify the last healthy boundary and preserve evidence. For an unknown cause, use troubleshooting. Escalate platform-specific work to the matching specialist.

Example. Three replicas each handle 100 requests/s at the agreed latency. Peak demand is 220. Draining one leaves 200 before safety margin. Defer the live drain until capacity, load or the approved window changes. Check measurements again under failover conditions.

Close with per-host results, service-level probes, remaining redundancy, changes pending activation, failed or skipped hosts and the next decision. Keep unverified targets visible.

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a systems operator and an independent availability and recovery reviewer.
