# Can this node leave service?

## Check each constraint independently

1. **Membership.** Read current quorum, expected votes, actual votes, link health and QDevice state. Account for hosts already down, planned outage and the next credible failure. Check quorum on the surviving side. An additional node for computation is not automatically an additional voter. Stop if views differ.
2. **HA and ownership.** Inventory both HA and unmanaged workloads. Check active and pending HA policy, node restrictions, affinity, anti-affinity, eligible groups, fencing and watchdog readiness. Avoid racing HA migrations. Document the disposition of stopped guests, templates, local disks and jobs too.
3. **Storage.** Verify every destination's access to actual bytes, local transfer space, snapshots, replication point and lag. For Ceph check MON quorum separately from PVE votes, OSD failure domains, pool size and min_size, PG availability, recovery pressure and free-space thresholds. Evaluate losing all daemons on the node together. Never lower protection settings to manufacture headroom.
4. **Compute.** Compare CPU model, feature flags, sustained load, NUMA, RAM under peak demand, ballooning assumptions, huge pages and pinned devices. Reserve host and storage-service memory first. Budget migration overhead and concurrent growth. A cluster-wide sum can conceal a per-node shortage.
5. **Network.** Map each guest NIC, VLAN, bridge, SDN zone, MTU and firewall path. Check destination uplinks, out-of-band access and migration bandwidth. For a 600 GiB copy at 100 MiB/s the theoretical minimum is 6144 seconds. Add write churn and overhead. Memory migration may not converge when dirtying outpaces effective transfer.
6. **Recovery.** Verify backups and an independent restore route, downtime window, task owner and application checks. Confirm an inverse migration is supported before relying on it. If returning to the original node is unsafe, decide on a compatible alternate placement.

## Optional arithmetic check

Use [the fixture](../examples/drain.json) to prepare a private JSON plan for **one** cluster. From this skill directory run [the offline helper](../scripts/check_drain.py) with Python 3.10+ (`py -3` on Windows, `python3` on macOS and Linux).

```text
python3 scripts/check_drain.py examples/drain.json
```

The example is synthetic. It has no connection to a live inventory. Use only a stable, fully online cluster with one vote per node, ordinary majority quorum and no QDevice. Copy the observed quorum threshold and vote total rather than assuming them. All fields are required. No online actions occur.

- List every member and the complete set of guest IDs that must move from the named source. Independently reconcile this list against current owner and HA state. The helper cannot detect omissions from a fabricated or stale inventory.
- Supply each destination's conservative free MiB before new placements and its additional reserve. For each workload provide budgeted MiB including overhead, independently reviewed eligible targets and one proposed target. Use consistent measurement times. Do not count the same reserve twice.
- Exit 2 means invalid or unsupported input. Exit 1 means a proposed assignment, available RAM or vote count is insufficient. Exit 0 means only that the supplied arithmetic fits. It cannot certify topology, storage, CPU, HA rules, quorum changes, backup quality or authorization.

In the fixture two votes remain against a threshold of two. There is no spare vote. Node B has zero remaining MiB *above* its reserve and node C has 2048. Moving guest 101 to C instead would exceed C's available budget by 6144 MiB. A policy requiring tolerance of one more voter loss blocks the original plan too.

## Execute only within the approved window

Use release-supported HA maintenance controls when applicable and observe completion. A requested state does not establish that the node is empty. Follow each migration task to its final status. Verify the destination owner, storage, guest network and a client check. Account for unmanaged guests explicitly. Stop on lost quorum margin, storage degradation, ambiguous ownership, unexpected writes or any failed acceptance test.

After service returns, verify the running kernel, corosync, storage, replication, scheduled jobs and application health. Inspect maintenance state explicitly after reboot. Restore the approved HA policy and observe any automatic failback before moving on. Re-evaluate the remaining failure budget.

[HA manager](https://github.com/proxmox/pve-docs/blob/master/ha-manager.adoc) · [PVE Ceph](https://github.com/proxmox/pve-docs/blob/master/pveceph.adoc) · [VM migration](https://github.com/proxmox/pve-docs/blob/master/qm.adoc)

## Find a candidate

From the skill folder run `python -B scripts/check_drain.py examples/drain.json --suggest`. This replaces all proposed targets in memory only. Supply a valid starting plan with a known alternative target for each guest, even when the current allocation is blocked. Every candidate must independently satisfy the eligible list and fit within free MiB after reserves. Remove ineligible targets before the search. An empty eligible list blocks the guest.

The solver tries constrained guests first and backtracks if a local choice strands others. With 12 and 8 GiB available, consider guests of 6, 5, 4, 4 and 1 GiB. Putting 6 on the smaller node first can strand the second 4. A working split is 6+5+1 and 4+4. The proposed placement is rechecked with the original validator.

Read original_blockers separately from blockers. ARITHMETIC_ONLY describes one candidate. BLOCKED reports a modeled contradiction. UNKNOWN means the 50,000-step budget ran out. Search accepts up to 128 guests and 64 destinations. Stop for unsupported inputs. Return the mapping, remaining RAM and vote margin. Validate CPU contention, shared bandwidth, anti-affinity, local storage, migration order and recovery independently. No move is executed.
