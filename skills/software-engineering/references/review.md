# Review a change as a caller would

## Establish scope before reporting defects

- For a branch review identify the requested target branch, common ancestor and candidate revision. For a proposed commit inspect the staged patch. For a working-tree review account separately for staged, unstaged and relevant untracked files. A clean unstaged diff can coexist with a substantial staged change.
- With Git available, read-only views include `git status --short`, `git diff --cached`, `git diff` and `git diff BASE...HEAD` after confirming BASE. A three-dot diff covers committed branch changes since the merge base. It excludes uncommitted edits. Do not fetch, switch branches, stash or reset just to inspect user work.
- Inspect renames, deletions, changed defaults, dependencies, migrations, generated output and tests. Match the exact candidate under review. Tests run on a working tree with extra changes may not prove the staged revision.
- For a large change make a coverage list by behavior and risk. Follow hot paths beyond changed lines. Prioritize durable writes, external contracts and failure recovery. State any excluded areas or unavailable base instead of claiming full coverage.

## Prove or discard each candidate finding

1. Describe the affected caller and a reachable state. Locate the changed line that permits it. Read surrounding guards, upstream normalization and downstream handling.
2. Compare the same input before and after the change. Establish whether the defect is introduced, pre-existing, intentionally changed or still uncertain. For a PR prioritize introduced problems. Separate unrelated observations.
3. Try to disprove the concern. Look for an enforcing constraint, alternate code path, existing test, documented invariant or version restriction. A plausible problem without a reachable trigger is a question, not a confirmed regression.
4. Give the smallest input, ordering or test that distinguishes good behavior from bad. State the actual consequence and a bounded correction. Label a static trace separately from an executed reproduction.

## Pick the lenses that fit

| Changed surface | High-value challenge |
| --- | --- |
| Parsing and defaults | Compare absent, null, false, zero, empty and invalid. Does fallback replace valid data or silently turn invalid data into a write? |
| API, CLI or event | Can an existing caller still parse status, fields, pagination, units, errors, exit code and output stream? |
| State and persistence | Can a partial write appear complete? Does rollback preserve accepted writes? Can mixed versions still read old and new records? |
| Concurrency | Can two workers pass the same check, a late result overwrite a newer one, or a retry repeat an external effect? |
| Resource lifetime | Trace ownership of handles, subscriptions, timers, pooled connections and background tasks through success, exceptions, cancellation and repeated initialization. |
| Performance | Count queries, network calls, copies and retained objects as input doubles. Verify representative cardinality before claiming a measurable slowdown. |
| Defensive correctness | Check that existing identity, tenant isolation, validation, redaction and permission checks still apply to changed paths using synthetic fixtures. Avoid exposing real records in evidence. |
| UI and accessibility | Check empty, pending, retry, keyboard interaction, navigation away and late responses. Confirm durable state after reload. |
| Tests | Would the new test fail against the broken candidate? Does the assertion exercise the public behavior or simply repeat implementation logic? |
| Maintainability | Show how duplicated policy, hidden state or a broken dependency boundary causes a concrete maintenance hazard. Separate preferences from defects. |

## Communicate a decision

Use project severity conventions where available. Otherwise rank by impact and likelihood. Blockers include reachable loss of durable data or a release that cannot start. High-impact findings break common workflows or silently corrupt results. Medium issues affect narrower supported paths. Keep low-impact suggestions clearly optional. Report confidence separately from impact. Avoid inflated severity and duplicate reports for one root cause.

Lead with findings ordered by importance. For each give severity, file and line or symbol, triggering condition, expected versus actual outcome, evidence, smallest correction and regression test. Use stable locations from the reviewed revision. Never invent line numbers. Put open questions and untested areas last.

Example finding. **High — reservation handler, quantity parsing.** The client sends zero to request validation. Truthy fallback replaces zero with one, so the handler consumes inventory. Default only an absent field. Assert rejection and unchanged stock for zero, null and false.

If nothing material survives verification, say so plainly. Name the scope, tests run and remaining uncertainty. Review is advisory unless the user requested changes. When implementation is authorized fix the issues, rerun affected checks and review the resulting diff again.
