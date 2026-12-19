# Test a performance claim

## Before comparing

- Define a useful completion and deadline. Pick one primary outcome and guardrails for failure rate, tail latency, cost and neighboring workloads. Distinguish logical requests from attempts and retries.
- Match workload mix, request sizes, concurrency, offered arrival rate, dataset, cache temperature, host limits, versions and measurement points. Report warm-up separately. Alternate trial order and repeat matched runs. Show variation and outliers. Do not discard slower runs without a documented external reason.
- A client that waits for each reply sends less traffic when the server stalls. Check scheduled versus actual sends, dropped requests, client saturation and queued work. This can hide delays under a fixed arrival rate. Avoid declaring higher capacity from a fixed-concurrency run alone.
- Compare percentiles only for the same population. Combine raw observations or compatible histogram bucket counts before deriving a percentile. Never average instance p99s. Check whether bucket bounds can resolve the target. See [Prometheus histograms](https://prometheus.io/docs/practices/histograms/).
- When success improves but error rate rises, examine timeout policy, rejected work and surviving requests. Include a denominator for every percentage. If baseline is zero report absolute changes. A drop from 5% to 3% is two percentage points or 40% relative.

## Offline lab

Use [compare.py](../scripts/compare.py) on [windows.csv](../examples/windows.csv) from the skill folder. Python 3.10+ standard library only. Use `py -3` on Windows or `python3` on Linux and macOS.

```text
python3 scripts/compare.py examples/windows.csv
```

Supply one complete attempt per row in UTF-8 CSV up to 4 MiB. Keep the header and units exactly. Use before or after, equal observation windows in seconds (at least one), one positive latency budget in milliseconds, status ok/error/timeout and finite nonnegative elapsed milliseconds. Include failed attempts. Split different workload classes into separate files. The helper cannot detect duplicate rows, unrecorded traffic or check whether workloads match.

The sample has four attempts per window. Successful p50 falls from 80 to 30 ms, but successes per second fall from 0.4 to 0.2. The proportion of all attempts that succeeded within 100 ms drops from 100% to 50%. Reject a claim of overall improvement.

Percentiles use nearest rank on successful attempts only. With four observations p99 is simply the maximum. The floor of 1% of the success count is a sample-size cue, never a confidence interval. Null percentiles mean no successes. Timeouts count as failures even if later processing finished.

## Change gate

Prefer passive observations first. For authorized experiments use an isolated workload with disposable data, a rate ceiling, resource headroom, an abort condition and a tested recovery route. Never write directly to a live block device, disable durability or flush production caches for a comparison. Verify correctness before speed. Roll back on guardrail regressions and report matching workload evidence, measured deltas and residual uncertainty.
