# Choose by evidence and scope

## Which interface can actually answer?

| Need | Prefer | Common mismatch |
| --- | --- | --- |
| Current account state | Authorized service read scoped to the right account and environment | A public help page describes defaults only |
| What the user can see | User-selected UI or attached browser, fresh page state | A different profile or administrative API sees other data |
| Changes on disk | Workspace file and version control evidence | Remote default branch omits local edits |
| State of a running process | Authorized observation on the actual runtime | Editing a config does not prove a reload |
| Identifier or capability | Available schema, current tool discovery and matching documentation | Guessing a parameter from a similarly named tool |
| Numeric aggregation | Reproducible calculation on complete authorized records | Trusting a rounded dashboard or first page |

Where two tools could work, prefer the one matching the requested surface and least disclosure with a verifiable result. If it lacks one needed capability, identify that gap. Change interfaces only when permitted and preserve the original target and constraints.

## Detect misleading success

- **Transport versus payload.** Check response type, item errors, warnings, expected keys and partial results. A login page may arrive in place of JSON. A valid envelope can contain failed items.
- **Scope.** Verify tenant, region, account, branch and filters. Check an existing known item if permitted. If it is absent too, resolve scope before declaring the dataset empty.
- **Freshness.** Compare observation time, revision and cache headers where available. For eventual consistency, prefer a job result or versioned read. Avoid refreshing a stale view indefinitely.
- **Coverage.** Determine whether totals refer to pages, filtered rows, unique objects or estimates. Follow the actual next token. A short or even empty page can have a continuation. Cap time, pages and records. Preserve the cursor privately for resumption only if the service allows it.
- **Truncation.** Distinguish display clipping from service limits. Re-request the narrow section or aggregate locally when authorized. Never paste the entire dataset into chat just to recover the last row.
- **Side effects.** A dry run may still invoke hooks. A click may enqueue work. Verify the resulting business object before acting again. If a previous operation is uncertain, use the recovery workflow.

## Worked handoff

The user requests a count of active accounts. Search returns 25 visible rows, a continuation and an estimated total of 200. Report only 25 observed so far if blocked. Otherwise hold the filter and snapshot fixed, continue, reconcile stable IDs and distinguish inaccessible rows. If the tool cannot supply a stable snapshot, state the measurement window and avoid claiming an exact point-in-time count.
