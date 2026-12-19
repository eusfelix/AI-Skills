# Acquire and normalize evidence

## Preserve context

Define one interval with a margin on both sides, a comparable healthy interval, affected service and expected event volume. Preserve original ordering and a manifest of source, file or channel, instance, boot, offsets, export time, filters, missing segments and collection errors. Record where access was denied. Preserve originals under the applicable retention policy.

Use the authorized platform's native filters at the source. These examples describe selectors, not authority to collect.

- Linux. For [journalctl](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html) choose the unit, boot, explicit time bounds, UTC display and structured output. Distinguish host from container journal. For text logs inventory rotated and compressed segments, inode changes, copy/truncate and overlaps. Limit decompressed size in an isolated workspace.
- Windows. Use Event Viewer or [Get-WinEvent](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.diagnostics/get-winevent) with bounded StartTime, EndTime, provider and channel. Preserve the original EVTX when available. Scope event IDs by provider and record IDs by machine and channel. Compare XML timestamp with localized display. Check any collection cap before inferring gaps.
- macOS. Use Console or a bounded `log show` interval with a process, subsystem or category predicate. Note privacy masks, persistence and available levels. Do not reveal private fields to fill a gap.
- Containers and orchestrators. Match pod or container UID, restart count, previous instance, stdout/stderr, node and workload revision. Compare collector receipt with producer timestamps. Check truncated lines and agent retries before deduplicating.
- Web and mail. Keep gateway status separate from upstream status. Confirm duration units in the actual log format. In mail traces follow each recipient and account for queue ID changes after reinjection.

## Normalize without losing evidence

1. Detect encoding, line endings and schema per source. For JSON Lines reject duplicate keys and keep malformed line references. For CSV respect quoting. For plain logs anchor on a known record prefix. Group stack frames and nested exceptions until the next valid prefix in the same stream. Mark orphan or interleaved fragments uncertain.
2. Keep timestamp text, precision, zone, event time and observation time separately. Derive UTC using explicit offsets. A missing year, daylight-saving fold, time-only field or unknown local zone needs corroboration. Do not infer the zone from the analyst's laptop. See [OpenTelemetry log fields](https://opentelemetry.io/docs/specs/otel/logs/data-model/).
3. Compare shared events across sources to estimate clock differences. Include precision, transit delay and jitter. A single receipt delay cannot isolate clock skew. If uncertainty intervals overlap, leave the order unresolved. Use monotonic durations within one process or boot only.
4. Redact credentials, tokens, cookies, personal data, bodies and sensitive query strings before sharing. Strip control codes from display copies. Use stable case-local labels for correlations. Treat timestamps and rare patterns as potentially identifying. Share the minimum relevant excerpt.
