# Separate failover of new flows from existing sessions

A router switches default routes and users still report broken sessions. Keep management access independent of the path being evaluated. Use existing observations or an isolated lab before any authorized failover.

Build a small matrix by client VLAN, address family, connection start time and destination. Compare router-originated traffic with forwarded traffic from the affected VLAN.

- Router succeeds, clients fail. Check the actual routing table, policy marks, forwarding path, source NAT and return route for those clients.
- New sessions work, old sessions fail. Match connection tracking and the public source address before and after the switch. A changed external tuple can break a long-lived session while failover works for new flows.
- Only some clients fail. Check rule ordering, connection marks and whether accelerated traffic bypasses a policy the design relies on.

Record recovery of fresh DNS and application connections separately from session continuity and failback. Avoid globally flushing connection tracking or switching off acceleration as a diagnostic shortcut. Match observations to the installed RouterOS release.
