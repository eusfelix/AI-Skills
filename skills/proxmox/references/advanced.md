# Prove evacuation feasibility and a PBS recovery path

After reserves, nodes A and B each have 12 GiB available. Guest X needs 10 GiB and can run on either. Guest Y needs 8 GiB and only A meets its storage constraints. Placing X on A first strands Y despite 24 GiB total. Place Y on A and X on B, then verify every remaining constraint.

For each guest and destination record CPU compatibility, pinned devices, bridge and VLAN availability, HA rules, local volumes including EFI and TPM state, storage access, replication freshness and permitted downtime. Identical storage names do not prove shared bytes. Include migration scratch space, simultaneous I/O and network headroom. Recalculate quorum and surviving capacity after each proposed move.

For the fallback, identify the PBS datastore, namespace, guest snapshot and key availability without exposing keys. Check excluded disks and data created after the snapshot. Test an authorized isolated restore with networking contained. Verify application consistency and elapsed time against recovery targets. If restore speed misses the window, revise the plan before draining the node.
