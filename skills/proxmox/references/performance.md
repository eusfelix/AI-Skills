# Diagnose throughput and latency

State the question in measurable terms: guest p99 write latency, sustained backup ingest, remote sync delay or time to recover a workload. Record the workload, block size, read/write mix, concurrency, cache state, sample window, actual bytes moved and background tasks. Collect a healthy baseline and a failing window under comparable conditions.

## Start with existing evidence

For an offline question use supplied measurements. Only on the authorized Linux node, select bounded reads appropriate to the installed stack. These examples need no workload generator. Skip unsupported commands and redact identifiers.

```text
lsblk -o NAME,TYPE,SIZE,ROTA,TRAN,MODEL
iostat -xz 2 6
zpool iostat -v 2 6
ceph -s
ceph osd perf
ip -s link show dev INTERFACE
```

Check whether the first sample represents cumulative history. Compare interval samples. Averages hide tails. Collect p95/p99 from application or workload histograms where available. Do not infer percentiles from mean await. Do not add stacked device counters as independent bytes.

| Pattern | Test the hypothesis |
| --- | --- |
| Guest latency climbs but host disks are quiet | Check guest filesystem, CPU scheduling, ballooning, virtual controller, queue limits, application locks, cache and per-guest I/O caps. |
| Device wait and queue depth climb together | Compare individual members, controller, thermal throttling, media errors, rebuilds and competing jobs. A utilization percentage alone cannot establish saturation on parallel hardware. |
| One ZFS pool stalls under sync writes | Compare sync workload and transaction latency, vdev skew, pool occupancy, fragmentation, ARC pressure and durable log path. Do not disable sync. |
| Ceph reads normal, writes slow | Compare OSD commit/apply latency, PG state, replica paths, recovery, slow devices and network drops. A single slow replica or saturated shared link can affect multiple guests. |
| PBS receives fewer bytes than PVE reads | Split source reads, changed bytes, deduplication, CPU for hashing/compression/encryption, wire transfer, destination chunk lookup and durable writes. |
| Fast backup, slow restore | Measure full read path, random chunk access, WAN, decryption, destination writes and application recovery. A small incremental send does not predict full restore time. |

## Calculate before tuning

- For fixed block sizes, MiB/s = IOPS × KiB per operation ÷ 1024. At 4 KiB, 10,000 IOPS is about 39.06 MiB/s. Use separate read and write distributions for mixed sizes.
- A 1 Gbit/s link has a raw ceiling near 119.2 MiB/s before overhead. Compare measured payload with wire bytes in the same interval. Compression, sparse data, cache and deduplication can change logical throughput.
- Use the slowest sustained *comparable payload* rate for a lower bound. At 200 MiB/s, 2 TiB needs about 2 h 55 min for transfer alone. A two-hour recovery objective fails even before validation. Check whether parallel workloads share that bottleneck.
- For an estimate across different representations compute each stage's bytes divided by its own sustainable rate. Fully overlapping stages cannot finish faster than the longest stage. Add sequential steps, waits, boot, replay and validation. Label estimates separately from observed recovery times.

## Only if an active benchmark is explicitly in scope

Use a disposable test workload and a dedicated scratch filesystem with known ownership. Define duration, size, queue depth, bandwidth cap, baseline, abort threshold and recovery plan. Confirm the installed fio tool and file mapping. Read-only tests can still saturate production. Use a pre-existing non-sensitive test file, read-only job mode, creation disabled and the tool's read-only guard for a read test. Never write to raw disks, guest images, live databases or PBS chunk stores as a benchmark.

Compare one change at a time with the same test and report median throughput, tail latency, errors, CPU and effect on other tenants. Record warm versus cold cache and sync semantics. Avoid globally dropping caches or disabling durability. Stop as soon as the agreed limit is crossed.

[iostat manual](https://man7.org/linux/man-pages/man1/iostat.1.html) · [zpool iostat](https://openzfs.github.io/openzfs-docs/man/master/8/zpool-iostat.8.html) · [fio reference](https://fio.readthedocs.io/en/latest/fio_doc.html) · [PBS data model](https://pbs.proxmox.com/docs/technical-overview.html)
