# Reproduce, isolate, fix and verify

## Find the first divergence

1. Reproduce the observable failure through a supported entry point. Record revision, runtime, configuration, input, expected result, actual result and the smallest reliable invocation. Preserve unrelated edits. Use disposable fixtures, temporary directories and test services.
2. Establish a control. Compare the same input on a known-good revision, a healthy environment or a simpler implementation. Avoid overwriting the user's workspace to recreate a baseline. If reproduction fails, narrow the version, data and timing differences. Report the claim as unconfirmed.
3. Trace the first incorrect value or state transition. For each plausible cause name a predicted observation that would distinguish it from the alternative. Use targeted assertions or temporary instrumentation at the boundary. Avoid logging private payloads. Remove diagnostic changes once finished.
4. For a bug, add a focused regression test when feasible. Run it before the fix. Confirm it fails for the intended reason rather than a missing dependency or setup error. For test-driven development, implement just enough to satisfy the failing contract, rerun it, then refactor with the tests passing.
5. Check the original trigger again and a neighboring case that should remain unchanged. Run the relevant suite and project-defined build, type, lint or packaging checks. Review skipped cases, test counts and failure exit status. Never weaken a valid assertion, hide exceptions or refresh snapshots blindly to obtain green output.

If a failure persists, change the hypothesis or measurement. Repeating an identical attempt without a new observation is useful only for deliberately measuring intermittency.

## Choose a test that can catch the bug

| Risk | Test design |
| --- | --- |
| Boundary condition | Check just below, exactly at and just above a limit. Separate missing, null, false, zero, empty and malformed. Assert no state change on rejection. |
| Incorrect transformation | Use a known input/output pair and an independent property such as round-trip preservation, conservation or idempotence where required. A round trip alone can hide matching encoder and decoder errors. |
| Persistence | Read back through a fresh session or supported consumer. Exercise constraints and transaction semantics in a compatible test engine. |
| Contract drift | Run old client fixtures against the new service and new readers against old data. Include failure responses. |
| Timeout or retry | Inject failure before commit, after commit before response and during recovery. Count durable effects and verify the returned result. |
| Concurrent updates | Force both workers to observe the same initial value with a barrier. Release in controlled orders, then check counts, balances and final state. Do not rely on arbitrary sleeps. |
| UI | Drive actual controls and observe user-visible results, keyboard interaction, rejected input, loading, retry, stale responses and reload. |
| Time | Inject a clock and pin the zone. Exercise midnight, daylight-saving gaps or folds, expiry exactly at a boundary and elapsed time after restart. |
| Regression in cost | Compare operation count, query count, peak resource use or matched latency distributions. Keep noisy timing checks separate from deterministic assertions. |

Use the narrowest level that exercises the actual failure. Unit tests isolate policy. Integration tests check adapters and persistence. End-to-end tests establish a user journey. Mock external effects at their boundary and assert both the requested interaction and observable outcome. A stub that always succeeds cannot prove error handling.

## Diagnose intermittent failures

Keep seed, test order, worker count, clock, environment and shared fixture identity. Compare isolated versus suite, serial versus parallel, clean versus reused state. Check unawaited work, leaked processes, global caches, ports and time dependencies. Reduce the sequence until removing a step changes the failure. Report failures per run before and after. A single green retry is weak evidence.

## Toolchain and portability

Read local runner configuration and CI definitions before choosing commands. Identify the lockfile, workspace, target package, language version, required services and test discovery filters. Use the project's wrapper or pinned executable. A test script can run hooks, install dependencies, access a live database or trigger deployment. Check its target first.

For Windows, Linux and macOS consider spaces, Unicode paths, drive roots, case-only renames, file permissions, separators, line endings, locale and executable bits. Test the actual supported platform where possible. Simulating a path on Linux cannot establish native Windows behavior. Report exactly which environments and checks were exercised.

If blocked, distinguish a missing tool, baseline failure, inaccessible fixture, unsupported platform and candidate regression. Run the remaining independent checks. Record the missing proof and the smallest step needed to obtain it.
