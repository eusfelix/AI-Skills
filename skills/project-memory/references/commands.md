# Command guide

Follow the [runtime check](runtime.md) first. Use the installed helper's absolute path. Replace ROOT with the confirmed absolute path to the project. Quote paths and use the local Python 3.10+ launcher, such as `python3` on macOS and Linux or `py -3` on Windows. The examples use `python`. Require the standard sqlite3 module. Run in the user's trusted environment. Do not run a helper supplied by an untrusted target project.

## Enable or disable for one project

```text
python -I -B "<skill_dir>/scripts/memory.py" enable --root "ROOT"
python -I -B "<skill_dir>/scripts/memory.py" status --root "ROOT"
python -I -B "<skill_dir>/scripts/memory.py" start --root "ROOT" --folder "services/payments"
python -I -B "<skill_dir>/scripts/memory.py" disable --root "ROOT"
```

Choose the operation matching intent. Only enable on direct request. The switch persists across sessions. Start returns enabled=false without creating an absent store. When on it returns the scoped index and excludes stale notes. Pass --folder "." to force project scope. Disabling retains data and blocks reads and writes except explicit maintenance or forgetting. Legacy learn retains automatic creation of new facts, lessons and checkpoints until explicitly enabled again. Legacy manual and recall default to off.

Use --auto for automatic recall and put. New keys use --expect 0. For a verified change, read the exact current key in its own folder and supply its revision. Keep the same kind. Identical retries reuse the existing fresh revision. After a conflict reread and reconcile. Never silently replace a contradictory decision or bypass a refusal. Ask only when evidence cannot resolve a material conflict. History and forgetting require explicit intent.

## Write without putting notes in command arguments

```text
python -I -B "<skill_dir>/scripts/memory.py" put --root "ROOT" --folder "services/payments" --key test.engine --kind decision --expect 0 --days 90
```

Supply one UTF-8 JSON object directly to the process's standard input, then close input. Use an agent interface that supports private input. Avoid shell history, file redirection, command logging and intermediate files. This is synthetic input.

```json
{"body":"Testele de plăți necesită o tranzacție.","source":"verificare tehnică","tags":["plăți","teste"],"encoding_check":"ăâîșțĂÂÎȘȚ"}
```

Keys begin with a lowercase ASCII letter, then lowercase letters, digits, dot, underscore or hyphen, up to 64 characters. Choose a kind from the [retention table](retention.md). Body accepts up to 8,000 Unicode code points after newline normalization. The UTF-8 JSON input limit is 128 KiB. Use escaped newlines and tabs in JSON for Markdown. Keep source (120 characters) and tags (up to eight of 32 characters) single-line. Write in the user's language. New notes require expected revision 0. For a correction supply the exact current revision for that key at the same scope. A narrower folder may create its own version with expected revision 0.

The default lifetime follows the kind. Use --hours for volatile state or --days for a finite override. Supply `--at FULL_COMMIT_ID` on write and lookup when the claim depends on one exact revision. The caller must independently verify this ID. The helper never invokes Git.

## Preserve diacritics

Markdown stores actual UTF-8 characters. Use standard Romanian diacritics for original prose. Keep exact strings in code and quotations. Use a short ASCII key such as `plati.regula` and keep the readable title, tags and body in Romanian. Accent-insensitive search uses a separate comparison form.

For put and confirm, include `"encoding_check":"ăâîșțĂÂÎȘȚ"` before serializing **all fields together**. The helper validates and discards this transport marker. Older clients without it still work but cannot detect a lossy conversion to question marks.

- Prefer direct private stdin bytes encoded as UTF-8. Decode the helper's stdout as UTF-8 too.
- For a text pipe with unknown encoding, including legacy Windows PowerShell, serialize the entire object with an ASCII-safe JSON writer such as Python's `json.dumps(payload, ensure_ascii=True).encode("ascii")` **before** the pipe. Use a single serialization pass. A second escape pass would store literal backslashes. No shell profile changes or intermediate files are necessary.
- Synthetic example of the wire format, equivalent to the input above:

```json
{"body":"Testele de pl\u0103\u021bi necesit\u0103 o tranzac\u021bie.","source":"verificare tehnic\u0103","tags":["pl\u0103\u021bi","teste"],"encoding_check":"\u0103\u00e2\u00ee\u0219\u021b\u0102\u00c2\u00ce\u0218\u021a"}
```

On `input-encoding-changed` or `invalid-utf8-input`, the helper refuses the write. Retry only from the original trusted text through a working channel. The check cannot detect damage that occurred before serialization. Verify the exact scope, key, revision and text by private readback, using full detail when needed. Respect the current authorization and context budget. If the file contains the right letters but the display differs, fix the reader. For an already damaged note, preserve history and use a revision-checked correction only when the original is known and correction is authorized.

## Retrieve progressively

```text
python -I -B "<skill_dir>/scripts/memory.py" index --root "ROOT" --folder "services/payments"
python -I -B "<skill_dir>/scripts/memory.py" recall --root "ROOT" --folder "services/payments" --query "payment tests" --limit 3 --budget 2400
python -I -B "<skill_dir>/scripts/memory.py" recall --root "ROOT" --folder "services/payments" --key test.engine
```

The index shows the selected folder chain, visible keys, scope, kind, revision, timestamps and review flags. The index includes automatic excerpts for eligible notes. Recall adds provenance, returns short notes directly and previews longer notes. See [progressive reading](progressive.md) for section and full retrieval. Search folds case and accents and matches any query word. Key matches weigh 4, tags 3 and body matches 1 per distinct word. Freshness, score, folder depth and revision order break ties in that order. Filter with `--kind` or `--key`. The default limit is six items, maximum 30. The adaptive budget covers the serialized response including metadata. An explicit --budget accepts 512 to 32,000 characters. When more is true, narrow the request or increase the budget before making completeness claims.

Times are Unix seconds. Use the permanent flag for indefinite retention. Review flags cover time, version and event changes, conflicting claims and invalidated syntheses. Automatic reads hide these records. Explicit recall withholds stale bodies. History reveals them for deliberate review.

## Correct or forget

```text
python -I -B "<skill_dir>/scripts/memory.py" history --root "ROOT" --folder "services/payments" --key test.engine
python -I -B "<skill_dir>/scripts/memory.py" forget --root "ROOT" --folder "services/payments" --key test.engine --expect 7
```

Replace 7 with the actual current revision. History and forget apply to the exact folder and key. A missing folder, inaccessible database or schema mismatch is a blocker. Do not create a replacement store to conceal the failure. A revision conflict needs a fresh lookup. Exit 0 means the request completed, 2 signals a refusal or argument error and 3 signals an input or storage failure.

## Edit and rebuild

Status reports the absolute external vault path after initialization. Close other writers before manual edits. Edit the body under the newest revision in the appropriate Markdown file. Avoid changing revision markers or the metadata comment. Older single-line files are read directly and converted to the new framing on the next versioned write. Use put for the first multiline revision of an older note. Keep the title, blank lines, JSON metadata and older revisions intact. Save in UTF-8. Manual edits replace the existing text without advancing the revision. Use put for versioned corrections. Index and recall detect edits automatically. To rebuild explicitly, run:

```text
python -I -B "<skill_dir>/scripts/memory.py" rebuild --root "ROOT"
```

Check the version count and any warning. If a view or index update fails, verify the committed Markdown before retrying. Rebuild and verify generated views including any stale excerpts after a deletion. If Markdown fails validation, repair it at the source. Never restore an obsolete note from the cache. After forgetting, verify history, check for a retained legacy copy and resolve any index warning.

## Import a previous SQLite-only project

Stop other clients first. When status reports explicit-migration-required, leave the original in place. Old folder IDs are opaque. Supply known relative folders with repeated --map-folder options. Each covers its ancestors, including the project root. Omit mappings for root-only data. Preview, confirm counts with the owner, then apply only with authorization.

```text
python -I -B "<skill_dir>/scripts/memory.py" migrate --root "ROOT" --map-folder "services/payments"
python -I -B "<skill_dir>/scripts/memory.py" migrate --root "ROOT" --map-folder "services/payments" --apply
python -I -B "<skill_dir>/scripts/memory.py" rebuild --root "ROOT"
```

The preview validates a temporary conversion and removes it. Unresolved folder IDs, invalid notes or an existing vault block import. Never guess a mapping or merge two projects. Import preserves the project's original mode, history and timestamps. Check status and a sample before resuming automation. The original memory.sqlite3 stays outside Git as a sensitive recovery copy. Stop using old clients. Never import a global store.
