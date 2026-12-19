# Locate the limiting resource

Compare intervals of equal length around the symptom and a matched control. Align clocks. For monotonic counters use change divided by elapsed time within the same instance and boot. Treat a reset as a boundary. Record sampling resolution. A one-minute average can hide a one-second stall.

## From observation to a falsifiable prediction

| Signal | Compare | What would change the diagnosis |
| --- | --- | --- |
| CPU busy | Per-core and per-thread time, runnable queue, frequency, throttling, host steal and guest entitlement | A capped container can wait while the host is idle. High wall time with low thread CPU suggests blocking. Profile on-CPU work separately from waits. |
| Memory growing | Working set, private allocations, file cache, reclaim stalls, major faults, swap activity, GC pause distribution and container limits | Compare retained memory after equivalent workloads and idle periods. Cache growth alone cannot establish a leak. Check allocation rate versus retention. |
| Storage slow | Read/write mix, block size, sync writes, queue depth, service latency, IOPS and throughput across guest, host, pool and device | Compare flush latency with the exact write path. Large sequential bandwidth can coexist with poor small synchronous writes. Avoid adding counters across virtual and physical layers. |
| Network slow | Per-direction bytes, retransmits, drops, RTT, handshake time, connection reuse, client receive speed and response size | If first byte is stable and transfer time tracks payload size, isolate transport or receiver before tuning SQL. Check shared backup or migration links. |
| Low CPU, high latency | Worker and connection pool wait, lock holders, thread starvation, downstream retries, timeouts and admission limits | Increasing a pool may simply move the queue to the database. Compare acquire time to actual service time and dependency capacity. |
| Periodic spikes | Backup, snapshot, compaction, garbage collection, scheduled jobs and deployment events | Compare unaffected nodes or days without the job at similar demand. A matching timestamp identifies a candidate only. |

## Platform choices

Pick a narrow view before a costly trace. Confirm availability, permissions, counter names and units for the installed version. These are inspection options, not a batch to execute.

- Linux. Use interval samples such as `vmstat 1 5`, `iostat -xz 1 5` and `pidstat -u -r -d 1 5` where installed. Separate any initial since-boot report. Compare host and relevant cgroup CPU limits, memory events and [pressure stall information](https://docs.kernel.org/accounting/psi.html). A busy percentage on a parallel device is insufficient to establish saturation.
- Windows. In Resource Monitor or Performance Monitor correlate logical processor, process ID, available memory, paging activity, physical disk latency, queues and network rate. Confirm localized counter names, instance mapping and seconds versus milliseconds. Use a short approved WPR/WPA trace for scheduling or I/O attribution if aggregate counters fail.
- macOS. Compare [Activity Monitor](https://support.apple.com/guide/activity-monitor/welcome/mac) CPU, memory pressure, compression, disk and network deltas. For a known process use an approved short Instruments profile. Account for power mode, background indexing and thermal limits.
- Virtualization. Map process to container, VM, host, NUMA placement and shared storage. On a slow PBS restore split source read, network, decompression and destination write. Identify the first sustained backlog. Check concurrent jobs before blaming the new disks.
- Inference. Separate queue time, time to first token, generation speed and end-to-end time. Match model revision, quantization, prompt and generated token counts, batch size, context cache and concurrency. Check VRAM pressure and CPU offload before interpreting GPU utilization.

## Sanity checks

At a stable 200 completed operations/s and mean residence time 0.075 s, expect about 15 in flight on average over the same boundary. A reported 150 warrants checking units, retries and different queue boundaries. Never substitute p99 for the mean. At 2,000 operations/s of 4 KiB each, expected payload throughput is about 7.81 MiB/s before overhead. Do not mix MB and MiB.

If profiling is authorized, cap duration, sample rate and storage. Avoid collecting payloads. Compare overhead with a control and stop when latency, errors or available space breach the agreed bounds.
