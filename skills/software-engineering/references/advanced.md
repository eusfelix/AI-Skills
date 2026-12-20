# Prove rollback across a mixed-version release

A field changes from a scalar to a structured value. During rollout old web instances, new workers and delayed jobs coexist. Fix the contract before choosing deployment order.

| Producer → consumer | Required evidence |
| --- | --- |
| Old → new | Recorded legacy fixtures still parse, including missing and null values |
| New → old | Compatibility representation survives an old reader and writer without losing new data |
| New → new | Round-trip behavior, validation and error semantics match the new contract |
| Delayed → rolled back | Queued events created during rollout remain processable after rollback |

Prefer an additive phase, readers tolerant of both shapes, then a controlled writer switch. Define the authoritative representation during transition. Protect backfills against concurrent edits and make them resumable. Test interrupted batches and old writers replacing entire objects.

In isolation write with the new version, roll back the reader and replay a delayed job. Verify actual data and side effects. Keep compatibility until consumers, queues and rollback windows are clear. A feature flag cannot reverse a destructive migration.
