---
name: network-engineering
description: "Design or review a network before changing it. Plan IP addressing, subnet boundaries, VLAN segmentation, firewall policies, redundant routing and failover. „Cum separăm rețeaua de oaspeți de cea a birourilor și alocăm subrețele?” For packet loss on an existing path use network-diagnostics."
---

# Network engineering

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Run the offline helper with Python 3 (`py -3` or `python` on Windows, `python3` on Linux or macOS). Run device-specific checks at the intended endpoint using that platform’s tools.

For a matching case, see [Verify redundancy under shared-path failure](references/advanced.md).

**Overlapping address space across tenants.** Run overlap checks per routing domain and address family. Identical prefixes in isolated VRFs can be intentional. At an interconnect map imports, translations and route selection in both directions. Trace one representative source and destination through the proposed change, including the return lookup. If two destinations become indistinguishable, block that interconnect until the design disambiguates them.

The optional prefix comparison helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

## Design the packet path

1. Build a flow matrix with source zone, destination, family, protocol, port, direction, expected decision and owner. Include management, DNS, time and return traffic. Record explicit isolation requirements.
2. Draw the hops and annotate each trunk, untagged boundary, gateway, policy, translated tuple, routing table and return route. Test address overlap per routing domain and across planned interconnects. From this skill directory run `python scripts/check_prefixes.py 192.0.2.0/25 192.0.2.64/26` for an offline overlap example. A containment may be intentional route aggregation.
3. Budget capacity for peak demand and a failed path. Check MTU after encapsulation and the effect of asymmetric return on stateful devices. Verify failure domains behind redundant uplinks.
4. Stage reachability before migrating users. Test one permitted flow and one expected isolation boundary with approved endpoints. Verify failover only under an authorized test plan. Roll back if management or intended isolation is lost.

Example. A VLAN is tagged on the switch uplink and untagged on an access port. Map the gateway attachment and ingress PVID as well. A correct VLAN ID alone leaves the return tagging decision unverified.

## Deployment checks

Use installed `network-diagnostics` for detailed path diagnostics, `mikrotik` for RouterOS, or `proxmox` for hypervisor networking when available. Choose the narrowest applicable workflow.

1. Establish topology, endpoints, source network or VRF, desired flow, direction, protocol, port, scope, recent change and expected result. Distinguish management-plane reachability from the affected application path.
2. Obtain bounded read-only evidence at the relevant points: addressing and routes, next hop, DNS resolution, path trace, interface counters, neighbor table, MTU, policy and NAT state. Compare opposite directions where asymmetric routing is possible. Avoid network-wide scans.
3. Match symptoms to likely layer and rank hypotheses. Select tests that distinguish name resolution, transport failure, routing, filtering, congestion or packet size. Note that ICMP success alone does not establish application connectivity.
4. For a change, identify exact target, affected traffic and management access, validation, backup, rollback and out-of-band recovery. Reuse approval for the specified network, firewall, NAT or routing change. Obtain any missing scope first. Preserve current management path.
5. Verify end-to-end traffic with the original protocol and destination, check adjacent services, and capture counters or configuration evidence. Report known facts, inference and unverified segments.

Use `safe-mode` to respect the selected session mode. Use the [expert-team contract](references/expert-team.md) with a network specialist and independent connectivity/security/recovery reviewer.
