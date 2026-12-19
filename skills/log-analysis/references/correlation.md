# From events to a defensible timeline

## Correlate

- Prefer an operation ID and trace plus span or attempt ID. Validate tenant, route and instance scope before joining. A reused ID can cover several attempts. A missing ID stays unlinked unless independent evidence supports the match.
- Draw the expected path from ingress through processing, persistence and response. For each boundary record observed time range, source reference, identifier, outcome and confidence. Compare against a healthy path. Look for an earlier resource error masked by a later generic failure.
- Count raw events, unique attempts and affected logical operations separately. Preserve retry count and original references. Deduplicate transport copies only using a stable event identity or corroborated provenance. Identical text within a second can describe different users.
- Group error signatures by component, error class, normalized message template and stable stack frame. Retain status codes, SQLSTATE, exception type and meaningful version or endpoint differences. Inspect representative raw records privately to catch over-grouping.
- Compare rates using equivalent traffic denominators and sampling coverage. A jump from 10 errors in 100 requests to 20 in 1,000 doubles the count but lowers the rate from 10% to 2%. Check release, node and tenant cohorts. Missing data, dropped collector buffers, changed sampling or a new log level can mimic recovery.
- Return the first proven divergence and the next observation that could refute the leading explanation. Separate technical findings from any customer-facing summary.

## Offline lab

Run [timeline.py](../scripts/timeline.py) on the [synthetic JSON Lines file](../examples/events.jsonl) from this skill directory using Python 3.10+ standard library. Substitute `py -3` on Windows for `python3` on Linux or macOS.

```text
python3 scripts/timeline.py examples/events.jsonl
```

Prepare one normalized JSON object per line. Use a full ISO date and time with T, seconds, optional 1–6 fractional digits and Z or an explicit numeric offset like +02:00. Supply nonempty strings for source and event (a stable category), and optionally trace. Keep a private mapping to originals when converting files. Maximum 4 MiB UTF-8, 65,536 characters per record. The helper skips blank lines, reports rejected line numbers and fails when none are valid. Always review rejected rows before drawing conclusions.

Output labels count from one independently per field in input order. They are local to one run. Raw labels, messages and extra fields are omitted. Output still includes timestamps and line numbers. Sorting uses reported UTC, without clock correction. Ties retain file order for display only.

Expected line order is 2, 1, 3, 4. Line 5 lacks an offset. Lines 1 and 4 represent two timeouts, but line 4 has no trace. Line 3 records a commit after line 1 on the reported clocks. A two-second clock uncertainty could reverse that ordering. Confirm authoritative commit state and attempt identity before retrying.
