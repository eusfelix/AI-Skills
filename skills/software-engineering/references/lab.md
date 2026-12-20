# Reservation review walkthrough

First read the [exercise](../examples/contract.md) and review the candidate without this answer key. The [runner](../examples/replay.py) compares status, receipt, remaining stock and the entire ledger. Each case starts fresh. Preparation and finish are scheduled explicitly. No network, external database, downloads or sleeps are needed.

Run from the skill folder with Python 3.10+ using `py -3` on Windows or `python3` on Linux and macOS. Run each command separately because the first intentionally returns exit code 1.

```text
python3 -B examples/replay.py candidate
python3 -B examples/replay.py corrected
```

The candidate fails six of thirteen scenarios. The [corrected fixture](../examples/corrected.py) should return exit code 0 with no failures. If Python is absent, trace the following cases manually. Distinguish manual analysis from executed tests.

## Findings by mechanism

1. **High — stale decision in prepare.** Prepare A and B before finishing either. Both see stock one. Both return 201 and stock becomes negative. With the same key, both can also create a receipt. Recheck the key and available units inside the indivisible finish operation. Testing two sequential requests misses this.
2. **High — invalid input causes a write.** The truthy fallback in prepare changes explicit zero, false and null to one. The baseline rejected these. Default only an absent field. Assert status 400, unchanged stock and no ledger entry.
3. **High — conflicting replay reports success.** Reserve A for one, then request A for two. Comparing only the key returns the first receipt as a successful retry. Compare normalized quantity before replay and return 409 without a state change on conflict.

Keep findings separate from new requirements. Replay support was absent in the previous release. Distinguish failures of that new contract from the old validation behavior that regressed.

## Follow-up challenge

Swap the finish order of competing requests. The winner can change but the conservation rule cannot. Start with two units and retry the same key after a lost response. Verify one receipt and one remaining unit. Then add a distinct key. A fix that simply rejects all further requests must fail.

The exercise assumes an uninterrupted finish and one tenant. The reference does not implement database isolation, crash recovery or a cross-process lock. A production review needs the actual state owner, transaction boundaries, uniqueness constraints, tenant scope and an integration test with separate workers.
