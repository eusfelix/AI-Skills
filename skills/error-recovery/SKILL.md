---
name: error-recovery
description: Recover a failed command, interrupted job, partial batch or uncertain write after a timeout. Decide what to reconcile, resume or retry without duplicating effects. „S-a blocat operațiunea. Pot relua fără să dublez?” For an ongoing service fault use troubleshooting.
---

# Recover an interrupted operation

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use when an attempted action failed, stalled, partly completed or returned an uncertain outcome. Preserve the user's goal and active limits. For an unexplained service outage start with `troubleshooting`. For a known product, retain its specialist.

**A batch failed between two durable steps.** For each item compare the authoritative receipt, downstream state and checkpoint. A committed payment with a missing notification needs a notification repair only. If the second system has no lookup by operation ID, hold that item as uncertain and continue independent work. Reuse an existing idempotency key only within its documented scope and lifetime.

The optional reconciliation helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

## Stop the loop

1. **Freeze repetitions of the affected action.** Record the last confirmed step, exact target and revision, operation or job ID, time and redacted error. Distinguish tool transport failure from process failure and application rejection. Changing clients can still repeat the same effect.
2. **Locate the effect boundary.** Did the request leave the client? Could a queue, worker, wrapper or automatic retry still act? Was anything accepted before the error? A timeout, missing response or cancellation does not prove a write failed.
3. **Reconcile once per logical item.** Use the authoritative target and original operation ID where authorized. Compare desired state, actual effect and pending work. Account for delayed visibility. If reads are unavailable, preserve uncertainty and continue independent work.
4. **Choose the narrowest next action** using the table. Preserve completed items. If the same error recurs without new evidence, stop the loop and change the hypothesis. Do not retry a denied operation by another route.
5. **Verify the original outcome.** Check actual state, missing and duplicate effects, downstream consumers and any work still pending. Report what succeeded, what remains unresolved, what was retried and which evidence would unblock progress.

| Observed state | Next action |
| --- | --- |
| Verified completed | Keep the result. Resume only unmet dependencies. |
| Accepted or running | Track the existing job within the available time budget. Do not resubmit. |
| Unknown or contradictory | Reconcile authoritative history and pending work before retry or rollback. |
| Confirmed no effect and no pending work | Correct a deterministic fault or consider a bounded retry for a transient cause. Recheck scope first. |
| Partial or wrong effect | Isolate affected items and assess repair or compensation. Rollback itself is a separate effect. |

For timeouts, backoff, checkpoint invalidation and non-reversible actions use [recovery decisions](references/decisions.md). For a mixed batch try the [offline journal exercise](references/lab.md).

Example. The client loses a reply while issuing a refund. Check the original transaction and provider reference. A pending refund blocks a second submission even if the local invoice still says paid.

Use `safe-mode` and the [expert-team contract](references/expert-team.md) with an operations specialist and an independent reviewer of duplicate effects and recovery. Reuse existing scoped approvals. Windows, Linux and macOS clients can target different machines. Preserve that distinction through recovery.
