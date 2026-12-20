# Order events when clocks disagree

Retain each original timestamp, source, clock offset estimate, uncertainty and collection time. Define offset as source clock minus reference clock. Subtract the offset to normalize.

- Service A logs send at 12:00:05. Its clock is 4 ± 1 seconds fast. The event falls between 12:00:00 and 12:00:02.
- Service B logs receipt at 12:00:01. Its clock is correct within 1 second. Receipt also falls between 12:00:00 and 12:00:02.
- The printed four-second reversal cannot establish causality or negative latency. A matched request and attempt ID can establish send before receipt. A shared trace alone may cover several attempts.

Prefer elapsed time from a single monotonic clock for durations. Separate queue delay, ingestion lag, retries and redelivery. A collector flushing in batches can reorder records. For each disputed link state whether order follows from identity, disjoint intervals or remains unknown. Preserve uncertainty when exporting the timeline.
