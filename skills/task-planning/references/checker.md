# Check a dependency plan offline

Use the [local script](../scripts/check_plan.py) with Python 3.10+ from the installed skill directory. It reads a JSON file and writes a report to standard output. No downloads, shell commands from the file or scheduling.

```text
py -3 scripts/check_plan.py "examples/release.json"
python3 scripts/check_plan.py "examples/release.json"
```

Choose the installed launcher, typically the first on Windows and the second on Linux or macOS. Without Python, apply the same rules manually.

For the [example](../examples/release.json), only `notes` is ready. The artifact exists but tests are blocked. Publication waits on both tests and notes.

Each task needs a unique `id` (ASCII letters or digits followed by letters, digits, underscores or hyphens, at most 64 characters), a `needs` list of prerequisite IDs and a `state`. Include a short redacted `note` except when pending.

| State | Meaning |
| --- | --- |
| pending | Unstarted. Ready only when every prerequisite is done. |
| done | Evidence recorded. All prerequisites must also be done. |
| blocked | An obstacle needs resolution. Describe it. |
| unknown | An attempt has an uncertain result. Verify its actual outcome before any retry. |

Exit 2 indicates invalid data such as a typo, duplicate, cycle or premature completion. Exit 0 means the supplied dependency state is consistent. It may still contain blocked or unknown work. The script does not check the truth of notes, resource conflicts, authorizations or real execution. If inputs change, invalidate affected results and downstream steps before checking again.
