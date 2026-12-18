---
name: software-engineering
description: "Implement features, debug application code, refactor APIs, review changes and add unit tests for a regression. „Am un bug în codul aplicației după refactorizare.” Pair with database-operations for live schema migrations or web-design for visual layout. For branch and merge operations use git-forgejo."
---

# Software engineering

Detect the project runtime and active shell. Respect the repository's Windows, Linux and macOS support matrix. Test path quoting, file case, line endings and executable permissions where relevant. Report untested platforms.

## Decide what must stay true

Trace one concrete input through the public entry point, validation, state change and returned result. Write a minimal failing example or name the observable gap. Identify who else calls the same function and which old records must still load.

| Change | Failure to exercise | Proof |
| --- | --- | --- |
| API contract | Missing field, explicit null, zero, old client | Compare status, body and persisted state |
| Async write | Timeout after commit, duplicate delivery, two workers | One intended effect and a recoverable result |
| Schema migration | Old row, interrupted backfill, mixed app versions | Reconciliation query plus application read |
| UI interaction | Slow response, invalid input, refresh or back | Actual controls, durable result and error recovery |

Example. Retrying an order after a timeout creates two rows. Trace when the idempotency key is created and enforce uniqueness at the durable boundary. Test concurrent replay of the same key and the same key with conflicting payloads. A disabled button only covers one client.

## Implementation and review

1. Inspect project instructions, entry points, callers, existing tests and working-tree state. Identify the expected behavior and a reproducible failing case or concrete acceptance criterion. Preserve independent user edits.
2. Trace the behavior through the normal entry point. Identify affected interfaces, data, error paths and concurrency or retry assumptions. Choose the smallest coherent change and reuse existing logic that preserves the required behavior.
3. Implement in the authorized scope. Keep code readable, handle supported inputs and avoid unrelated formatting or configuration changes. For migrations, define forward and recovery behavior including pre-existing data.
4. Run relevant existing tests, compilation or static checks and focused regression tests where needed. Verify normal entry-point behavior and relevant failure cases. On failure, isolate the cause and rerun affected checks after fixing it.
5. Review the final diff and report changed behavior, evidence, remaining limitations and any migration/recovery decisions.

Use `safe-mode` for sensitive effects such as material overwrites, deployment, destructive migration or access changes, respecting the selected session mode and applicable authorization requirements. Use the [expert-team contract](references/expert-team.md) with an implementation specialist and independent regression/recovery reviewer.
