---
name: server-management
description: "Plan maintenance windows, rolling updates, capacity and availability across hosts. Check service dependencies and how to keep operating during an outage. „Cum facem mentenanță pe rând pe mai multe servere, fără întreruperi?” Pair with ansible for automated rollout or proxmox for VM placement."
---

# Server management

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Separate the controller from each managed OS. Use SSH, an approved Windows management session or the provider console as appropriate. Confirm the target hostname before interpreting service, reboot or package state.

For a matching case, see [Size a maintenance wave against simultaneous failures](references/advanced.md).

**A node passes health checks but cannot take traffic.** Before advancing a maintenance wave, compare readiness with real request share, queue drain, error rate and dependency readiness. A warm-up or failed registration may leave healthy nodes idle. Recalculate capacity using only nodes that actually serve the relevant workload. Hold the next wave until a representative transaction succeeds through the load balancer and capacity margin is restored.

The optional maintenance helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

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
