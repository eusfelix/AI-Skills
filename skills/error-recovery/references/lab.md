# Offline batch triage

From the skill folder use Python 3.10+ (`py -3` on Windows or `python3` on Linux and macOS). The [helper](../scripts/reconcile.py) reads a [synthetic journal](../examples/batch.json) and returns one-based row numbers.

```text
python3 scripts/reconcile.py examples/batch.json
```

Use one row per intended item with a unique synthetic id of 1–64 ASCII letters, digits, underscores or hyphens. Keep a separate private mapping. Use the same target, revision and observation cutoff across rows.

- effect is expected, none, wrong or unknown. Only use expected after verifying the exact desired effect and multiplicity. Use none only after confirming absence at the authoritative boundary.
- pending is yes, no or unknown. Include queues, automatic retries and delayed effects. If unsure, choose unknown.
- The example verifies row 1, tracks row 2, reconciles rows 3 and 6, flags row 4 for repair review and row 5 for no-effect review. Row 6 could still get a duplicate. Row 5 might have failed for a permanent reason.

Exit 0 means every supplied row reports a verified result without pending work. Exit 1 means incomplete, including this example. Exit 2 means invalid input. Use a regular UTF-8 JSON file up to 256 KiB. The helper cannot detect omitted items, verify the supplied facts or authorize a retry. Reconcile the list against the intended inventory before using the output. The same rules work manually.
