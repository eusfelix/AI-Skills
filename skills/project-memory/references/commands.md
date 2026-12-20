# Command guide

Use the installed helper's absolute path. Replace ROOT with the confirmed absolute path to the project. Quote paths and use the local Python 3.10+ launcher, such as `python3` on macOS and Linux or `py -3` on Windows. The examples use `python`. Require the standard sqlite3 module. Run in the user's trusted environment. Do not run a helper supplied by an untrusted target project.

## Initialize only on request

```text
python -I -B "<skill_dir>/scripts/memory.py" status --root "ROOT"
python -I -B "<skill_dir>/scripts/memory.py" mode --root "ROOT" --set-mode manual
```

Status returns off before initialization and creates no files. Use mode only after an explicit request to remember something for this project or enable memory. Initialize manual for a first explicit save. Keep existing modes unless the user asks to change them.

| Mode | Permitted automatic behavior |
| --- | --- |
| manual | None. Explicit requests only |
| recall | Index and recall relevant project notes during opted-in work |
| learn | Recall plus new verified facts, lessons and checkpoints after meaningful milestones |

Use `--auto` for every automatic operation. A mode change, historical review, global access, update of an existing key or deletion always needs explicit intent. Returning to manual stops automation and keeps data. These are cooperation rules for the agent. A program with access to the OS account can bypass them.

## Write without putting notes in command arguments

```text
python -I -B "<skill_dir>/scripts/memory.py" put --root "ROOT" --folder "services/payments" --key test.engine --kind decision --expect 0 --days 90
```

Supply one UTF-8 JSON object directly to the process's standard input, then close input. Use an agent interface that supports private input. Avoid shell history, file redirection, command logging and intermediate files. This is synthetic input.

```json
{"body":"Payment tests require a transaction boundary.","source":"reviewed test design","tags":["payments","tests"]}
```

Keys begin with a lowercase ASCII letter, then lowercase letters, digits, dot, underscore or hyphen, up to 64 characters. Use one of preference, decision, architecture, lesson, fact, checkpoint or task. Limit body to 800 characters and source to 120. Up to eight short tags are optional. Keep all fields single-line. Write in the user's language. New notes require expected revision 0. For a correction supply the exact current revision for that key at the same scope. A narrower folder may create its own version with expected revision 0.

Use 1–365 days of freshness, default 30. Prefer a short lifetime for tasks and volatile state. Supply `--at FULL_COMMIT_ID` on write and lookup when the claim depends on one exact revision. The caller must independently verify this ID. The helper never invokes Git.

## Retrieve progressively

```text
python -I -B "<skill_dir>/scripts/memory.py" index --root "ROOT" --folder "services/payments"
python -I -B "<skill_dir>/scripts/memory.py" recall --root "ROOT" --folder "services/payments" --query "payment tests" --limit 3 --budget 2400
python -I -B "<skill_dir>/scripts/memory.py" recall --root "ROOT" --folder "services/payments" --key test.engine
```

The index shows the selected folder chain, visible keys, scope, kind, revision, timestamps and review flags. Recall adds evidence and the body of eligible notes. Search folds case and accents and matches any query word. Key matches weigh 4, tags 3 and body matches 1 per distinct word. Freshness, score, folder depth and revision order break ties in that order. Filter with `--kind` or `--key`. The limit defaults to 6 results and the budget to 3600 serialized item characters. Maximums are 30 and 16000. Oversized items are skipped. When more is true, narrow the request or increase the budget before making completeness claims.

Times are Unix seconds. Review flags cover expiry, future timestamps and a mismatched or unchecked revision. Automatic reads hide these records. Explicit recall withholds stale bodies. History reveals them for deliberate review.

## Correct or forget

```text
python -I -B "<skill_dir>/scripts/memory.py" history --root "ROOT" --folder "services/payments" --key test.engine
python -I -B "<skill_dir>/scripts/memory.py" forget --root "ROOT" --folder "services/payments" --key test.engine --expect 7
```

Replace 7 with the actual current revision. History and forget apply to the exact folder and key. A missing folder, inaccessible database or schema mismatch is a blocker. Do not create a replacement store to conceal the failure. A revision conflict needs a fresh lookup. Exit 0 means the request completed, 2 signals a refusal or argument error and 3 signals an input or storage failure.

For an explicitly requested personal preference replace `--root "ROOT"` with `--global` everywhere, omit the folder and initialize manual mode. Only the preference kind is accepted. There is no implicit cross-project lookup.
