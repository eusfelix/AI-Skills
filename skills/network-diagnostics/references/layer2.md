# VLAN, bridge and bond boundary

Draw only the relevant path: guest NIC -> virtual port -> bridge/VLAN -> bond/NIC -> switch -> gateway. Record tagged/untagged expectations and where tagging occurs. Distinguish the host management network from guest networks before suggesting any change.

On a Linux bridge, selectively inspect:

```sh
ip -d link show
bridge link show
bridge vlan show
bridge fdb show br br0
```

Replace `br0` with the actual bridge. Check VLAN filtering, port PVID and untagged/tagged membership on both ingress and egress. A bridge existing and being UP does not establish forwarding for a guest VLAN. Use FDB observations as time-sensitive evidence, not an inventory of permanently attached devices. [iproute2 bridge manual](https://man7.org/linux/man-pages/man8/bridge.8.html)

For a Linux bond, read the relevant `/proc/net/bonding/<bond-name>` status. Compare mode, active member, link health and, for 802.3ad, partner/aggregator state with the switch. LACP needs compatible switch configuration. A single flow does not necessarily use the sum of member link bandwidth; distribution depends on hashing and direction. Do not toggle members to prove failover on a live management path without the owning change workflow. [Kernel bonding documentation](https://www.kernel.org/doc/html/latest/networking/bonding.html)

For Proxmox, use the Proxmox skill to inspect persistent network ownership, firewall backend, guest configuration and cluster dependencies. For RouterOS, use the MikroTik skill for bridge VLAN tables, hardware offload and firewall configuration. Do not apply Linux commands to RouterOS or treat hypervisor access as guest access.

Capturing at two adjacent boundaries can localize a missing frame. VLAN offload and capture placement can hide or change apparent tagging; absence of a visible tag in one host capture is not enough to change a trunk. Do not disable offload/STP or rebuild a bridge as a first diagnostic step. Compare a known working guest on the same path where available.
