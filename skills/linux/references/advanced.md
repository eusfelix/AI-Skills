# Distinguish a local memory limit from a host-wide kill

A worker exits with status 137 while the host appears to have ample memory. The exit code alone does not establish the sender or reason.

1. Bind the incident to host boot, service instance, process lifetime and workload cgroup. Collect the corresponding kernel, supervisor and workload events. Check for explicit stops and shutdown deadlines.
2. On cgroup v2 inspect the applicable memory limits, current use, memory.events and, when available, memory.events.local at the workload and ancestors. Compare deltas over a known interval. A sibling can consume a shared parent budget.
3. Look for kernel evidence naming the victim and limiting context. Compare host pressure, swap activity and reclaim stalls during the same interval. A post-restart reading can miss the peak or refer to a new cgroup.
4. Separate the triggering allocation from the victim. Verify whether batch size, concurrency or another tenant changed.

Use a bounded non-production replay to compare peak use, throughput and kill counters. Avoid increasing limits until parent headroom and the impact on neighbors are known.
