# Fleet inventory and maintenance waves

## Assemble one dated snapshot per administrative domain

Start with the approved inventory, not a network sweep. Record UTC collection times, site, stable cluster or standalone identity, expected node list, current API endpoint and role. A DNS alias can point at the same cluster. A VMID or a node name can recur in unrelated clusters. Key a workload by administrative domain, cluster and guest ID. Never combine votes, capacity or job histories across clusters.

On a confirmed PVE member check local API help and select only the needed reads. From Windows, Linux or macOS an approved HTTPS client can use the corresponding GET routes on that cluster. A shell command below belongs on PVE. Keep raw records private.

```text
pvesh get /cluster/status --output-format json
pvesh get /cluster/resources --type node --output-format json
pvesh get /cluster/resources --type vm --output-format json
pvecm status
ha-manager status
pvesr status
```

Check version support, privileges, standalone status and whether HA or replication is configured before interpreting results. Read cluster-wide lists once per cluster, then query individual nodes for missing details. Reconcile results against the expected list and node-local state. Account for paginated histories, permission filters, stale metrics and duplicated rows during moves. Keep concurrent reads bounded. Back off on overload. Stop automation on identity mismatch.

| Record | Capture only what the decision needs |
| --- | --- |
| Cluster | Expected/online members and votes, threshold, QDevice, corosync link state, HA controller, clocks, shared failure domains |
| Node | Package and running kernel versions, pending changes, CPU compatibility and pressure, usable RAM after reserve, NIC paths and storage roles |
| Workload | VMID, type, authoritative owner, HA rules, dependencies, pinning, replication lag, disk and network mapping, downtime and validation owner |
| Recovery | Backup server and namespace, last usable point per workload, verification and isolated restore result, unprotected disks and external dependencies |

Report totals as expected, observed, missing, stale and contradictory. Separate unknown from healthy. For example, 17 reporting nodes out of 18 is incomplete coverage even if all 17 report normal status.

## Sequence work

1. Rank shared risks before peripheral failures. Identify common power, switch, replication, backup and storage dependencies across clusters. Avoid simultaneous load spikes against a common backend.
2. Define change groups by supported migration direction, version, hardware, workload class and failure domain. Include standalone systems separately. For a singleton, specify the outage unless an alternative service path has been demonstrated.
3. Pick one reversible, representative first node. Apply the [evacuation checks](drain.md). For patching follow [version-specific upgrade checks](api-upgrades.md). Prevent competing schedulers and operators from acting on the same guest.
4. After each node refresh membership, service health, replication and storage state. Compare actual workload placement with the plan. Recalculate before the next node. Do not copy a previous step's approval or topology to an unrelated cluster.
5. Keep a resumable ledger with cluster, node, task ID, before and after state, update time, evidence, remaining risk and next owner. On interruption resume from observed state instead of the last submitted command.

Useful upstream references include the [PVE API shell](https://github.com/proxmox/pve-docs/blob/master/pvesh.adoc), [cluster manager](https://github.com/proxmox/pve-docs/blob/master/pvecm.adoc) and [replication](https://github.com/proxmox/pve-docs/blob/master/pvesr.adoc). Match the installed release before using syntax.
