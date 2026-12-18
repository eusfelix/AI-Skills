# Cluster, HA and network operations

## Quorum and HA

Build a membership table from reachable nodes and trusted console/power evidence: expected/current votes, quorate partition, qdevice, corosync links, storage reachability and guest ownership. An API timeout does not prove a node or VM stopped. Never infer a healthy partition from one screenshot.

In quorum loss, continue diagnosis of links, time, service logs and membership. Do not use forced expected votes, local pmxcfs mode, lock removal or firewall shutdown as the first response. A recovery plan must establish that competing writers cannot access shared resources before restarting a guest elsewhere. HA resource recovery belongs to the HA control path; do not race it with manual guest starts.

For maintenance, use version-supported HA maintenance controls and observe completed evacuation, not just the requested maintenance flag. Calculate remaining compute/storage capacity and quorum after the planned outage. Inspect supported HA rules/groups for this release. Never copy newer disarm/fencing syntax from upstream master into an older cluster or disable protection for convenience. Record any deliberate protection gap and its restoration test.

Node join/removal changes cluster identity and configuration. Check existing guests, replication jobs, HA rules, Ceph services and backup/recovery first. Joining is not a harmless way to aggregate populated standalone hosts. Keep retired nodes from reappearing with stale shared-storage access. Use the exact supported procedure for the observed topology; this skill supplies no universal force-recovery recipe.

## Bridges, VLANs, bonds and firewall

Trace physical NIC -> bond -> bridge/OVS/SDN -> guest NIC and tagged/untagged VLAN at every hop. Match switch configuration, native VLAN, allowed VLANs, MTU across the full path and LACP mode/peer state. Identify which interface carries management and corosync before proposing a change. Avoid moving all cluster links together.

Inspect ifupdown2 availability, active versus staged configuration, included files and SDN ownership. A live reload may interrupt access; it is not an automatic safe operation. Save the current relevant configuration and establish an independent console and usable rollback before applying. Validate syntax with the installed tool's supported check mode rather than inventing a dry-run flag.

Detect actual firewall packages, active backend and configured datacenter/node/guest scope. `pve-firewall` and nftables-based `proxmox-firewall` require different inspection and compatibility checks. Read the release documentation before any backend switch; check installed package support and documented restart requirements. Do not add a second firewall manager or flush generated rules. Preserve management, corosync and storage flows with narrow rules tied to observed endpoints. Verify new and existing connections, guest-to-guest paths and IPv6 where applicable.

Sources: [Cluster manager](https://github.com/proxmox/pve-docs/blob/master/pvecm.adoc), [HA](https://github.com/proxmox/pve-docs/blob/master/ha-manager.adoc), [Network](https://github.com/proxmox/pve-docs/blob/master/pve-network.adoc), [Firewall](https://github.com/proxmox/pve-docs/blob/master/pve-firewall.adoc). Reviewed 2026-10-15. Upstream master is a capability reference, not proof of installed support or production readiness.
