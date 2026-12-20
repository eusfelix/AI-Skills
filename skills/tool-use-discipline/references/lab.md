# Check a paginated result offline

Use the [helper](../scripts/check_pages.py) on the [two-page fixture](../examples/pages.json) from this skill folder. Python 3.10+ standard library. Use `py -3` on Windows or `python3` on Linux and macOS.

```text
python3 scripts/check_pages.py examples/pages.json
```

This exercise assumes an exact total of distinct objects, stable snapshot and a forward-only cursor that must advance. Use it only with matching semantics. For overlapping windows, estimates or a live feed, derive the correct contract first.

Use a regular UTF-8 JSON file up to 256 KiB. Supply total and a nonempty pages array. For each page include snapshot, input cursor, next and ids. Map tokens, snapshots and record IDs consistently to nonsecret labels using 1–64 ASCII letters, digits, underscores or hyphens. Use null for the initial cursor and terminal next only. Never copy real bearer tokens.

There are four rows but only three unique IDs. Page 2 repeats b, returns its own cursor and never terminates. The count cannot be certified. Replacing the second page with the same snapshot, input p2, IDs c and d and null next yields a consistent example.

Exit 0 means internal consistency only. Exit 1 reports problems with one-based page numbers or null for a global mismatch. Exit 2 means invalid input. The helper cannot prove membership, source authenticity, correct filtering or that the total is accurate. Verify a known control separately. Without Python, trace the cursor and mark each ID once by hand.
