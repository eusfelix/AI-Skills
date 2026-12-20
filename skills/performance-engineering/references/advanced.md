# Detect a regression hidden by a faster average

Use the same time window definition and successful-request boundary for both builds. Include errors and timeouts separately. In this example each build handles 1,000 requests.

| Request class | Before count / mean | After count / mean |
| --- | ---: | ---: |
| Read | 500 / 10 ms | 900 / 12 ms |
| Write | 500 / 100 ms | 100 / 110 ms |

The aggregate improves from 55 ms to 21.8 ms while both classes slow down. Reweight the new means to the original 50/50 mix. The result is 61 ms, a regression of 6 ms or about 10.9%. State which mix represents the user workload.

Do not average p95 values. Recompute from observations or compatible histogram counts under a stated mix. Repeat at matched offered load, cache state, payload size and concurrency. Measure completed throughput and rejected or queued work. If the class regression persists, profile that path and compare repeated runs against normal variance before attributing cause.
