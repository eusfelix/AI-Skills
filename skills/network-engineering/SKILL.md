---
name: network-engineering
description: Plan, analyze and diagnose IP networking, routing, VLANs, DNS, MTU, reachability and traffic flows. Use for portable network engineering workflows; prefer existing platform-specific skills for router, firewall or hypervisor configuration.
---

# Network engineering

Use installed `network-diagnostics` for detailed path diagnostics, `mikrotik` for RouterOS, or `proxmox` for hypervisor networking when available. Choose the narrowest applicable workflow.

1. Establish topology, endpoints, source network or VRF, desired flow, direction, protocol, port, scope, recent change and expected result. Distinguish management-plane reachability from the affected application path.
2. Obtain bounded read-only evidence at the relevant points: addressing and routes, next hop, DNS resolution, path trace, interface counters, neighbor table, MTU, policy and NAT state. Compare opposite directions where asymmetric routing is possible. Avoid network-wide scans.
3. Match symptoms to likely layer and rank hypotheses. Select tests that distinguish name resolution, transport failure, routing, filtering, congestion or packet size. Note that ICMP success alone does not establish application connectivity.
4. For a change, identify exact target, affected traffic and management access, validation, backup, rollback and out-of-band recovery. Obtain concrete authorization before network, firewall, NAT or routing changes. Preserve current management path.
5. Verify end-to-end traffic with the original protocol and destination, check adjacent services, and capture counters or configuration evidence. Report known facts, inference and unverified segments.

Use `safe-mode` to respect the selected session mode. Use the [expert-team contract](references/expert-team.md) with a network specialist and independent connectivity/security/recovery reviewer.
