# Decide what can safely resume

## Distinguish the failed layer

| Evidence | First check | Stop or recovery condition |
| --- | --- | --- |
| Local parser rejects an argument | Determine whether any wrapper, expansion or previous pipeline step ran | Correct syntax against the actual tool version. Treat earlier effects separately. |
| Access or policy refusal | Verify intended identity, target and explicit scope using existing evidence | Respect denial. Name the missing authorized capability. Never rotate accounts or bypass controls. |
| Conflict or stale revision | Compare current object ID and revision to the reviewed copy | Recompute against fresh state. Do not overwrite another writer. |
| Rate limit or temporary outage | Check documented retry guidance, client retries and shared budget | Delay only within the deadline. Avoid multiple layers multiplying retries. |
| Connection loss or cancellation | Find accepted job, durable receipt, current state and pending effects | Wait for terminal evidence. A caller stopping does not cancel a worker. |
| Partial completion | Map records by stable logical key and revision | Continue independent items. Preserve confirmed results, reconcile unknowns and isolate wrong effects. |
| Invalid output after exit zero | Verify size, content, format and intended consumer | Preserve the prior good artifact. Rebuild only the failing stage when its inputs are unchanged. |

## Bound the next attempt

For a transient read, cap total attempts, elapsed time and cost before retrying. Honor server guidance. If permitted, space retries with increasing delay and jitter. Stop at success, cancellation, the deadline, an access denial or evidence of a deterministic cause. Example: with seven seconds remaining and a ten-second minimum wait, return pending or defer within the existing workflow. Do not send early.

For mutations distinguish HTTP method from business effect. Confirm that the provider supports replay for this exact operation, identity and payload, and that its key remains valid. Retain the original key when replay is appropriate. A new key may create a second effect. If a timed-out response contains no ID, use an authorized business reference lookup. A missing row on a lagging replica cannot settle the decision.

## Recover a workflow

Keep a compact checkpoint with the logical action, target, input revision, last verified output, outstanding job and next condition. Reuse an intermediate result only while its dependencies match. A build artifact can remain valid when upload fails. A source change invalidates tests for the old build.

For an incorrect result compare repair, forward completion and reversal. Identify downstream readers, irreversible notifications and writes by other actors. Restoring an old snapshot can erase newer good work. Use an isolated copy for reconciliation first. Verify both the repair and any compensation separately.

Share the shortest useful record: completed items, unresolved effects, cause if supported, action taken, last observation and next check. Keep secrets and raw customer identifiers out of reports.
