---
name: performance-engineering
description: Measure workload regressions and diagnose slow requests, high latency, CPU saturation, memory pressure, disk I/O, network bottlenecks and throughput regressions. Compare benchmarks, p95 and p99 under matched load. „Serverul merge greu și timpul de răspuns a crescut.” For long-term fleet sizing use server-management.
---

# Performance engineering

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Start with a user-visible symptom, a matched healthy interval and a target. Use supplied evidence for offline work. Select the affected operation, workload class, environment and measurement boundary. Keep client latency, server time and queue time distinct.

For a matching case, see [Detect a regression hidden by a faster average](references/advanced.md).

**A faster percentile may hide dropped work.** Reconcile offered, admitted, completed, timed out and still pending work over the same steady window, accounting for the initial backlog. If only successful completions enter the histogram, report the excluded share beside each percentile. Repeat with matched arrival rates and workload mix. Check useful throughput and the error budget before accepting a latency gain.

The optional benchmark comparison helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

1. Establish baseline and impact. Record offered load, completed rate, success within budget, error and timeout counts, p50, p95, p99 and sample size. Separate cold starts, cache hits, regions, tenants, payload sizes and revisions. Compare like with like before pooling.
2. Follow the critical path. Split client wait into resolution, connection, TLS, server wait and transfer when available. Inside the service distinguish queued, running, blocked and downstream time. Do not sum overlapping spans, nested calls or independent p99 values.
3. Identify the first queue that grows as useful throughput flattens. Compare utilization, saturation and errors per resource at the affected layer. A busy component can be doing useful work. Demand evidence that it limits the target.
4. Predict what should improve if the leading hypothesis is correct. Identify a competing explanation and choose one low-impact check that distinguishes them. Change one variable only after authorization.
5. Verify the original symptom under matched demand. Check throughput, errors, resource cost and other tenants alongside latency. Report measured change, scope, confounders, remaining uncertainty and rollback trigger.

## Choose a branch

- [CPU, memory, storage, network and application queues](references/isolation.md) for discriminating measurements and platform tools.
- [Benchmark design and offline sample comparison](references/benchmark.md) for regression claims and experiments.
- Use `log-analysis` for timestamp correlation, `proxmox` for hypervisor and PBS procedures, `database-operations` for SQL and `linux` or `windows-management` for host changes.

Example. Mean CPU is 12% on eight logical CPUs. One serialized thread may still saturate one CPU. Check per-thread execution and queue delay before recommending more cores.

Use `safe-mode` and the [expert-team contract](references/expert-team.md) with a performance specialist and an independent reviewer of workload comparability and recovery. Windows, Linux and macOS can be operator platforms. Run diagnostics only on the correct authorized target. A request to analyze never authorizes stress tests, cache eviction, production profiling, service changes or reboots.
