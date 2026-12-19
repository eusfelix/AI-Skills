# Offline comparison of two execution plans

Use [compare_scope.py](../scripts/compare_scope.py) from the installed skill directory with the [synthetic example](../examples/drift.json). Python 3.10+ standard library only. Use py -3 on Windows or python3 on Linux and macOS.

```text
python3 scripts/compare_scope.py examples/drift.json
```

Supply one local UTF-8 JSON file up to 256 KiB. Each snapshot contains host, shell, identity, context, cwd, executable, version, ordered argv excluding the executable and a nonempty list of unique concrete targets. Use synthetic or consistently redacted labels. Keep secrets out of the input. Preserve exact argument boundaries, including empty arguments. The helper treats target membership as a set. Review rollout order separately.

The expected plan represents the reviewed invocation. Observed means the proposed final invocation from a trusted independent source, before execution. Do not run a risky command to capture its arguments. A single unresolved string pasted twice proves nothing. If target expansion is unknown, stop at manual review.

Exit 0 means the supplied fields match. Exit 1 means drift. Exit 2 means invalid input. The example changes context, splits the second argument and adds a target. Compare the reported argument positions (one-based) and target counts with the private source. The tool emits no argument values. It cannot resolve paths, inspect hosts, simulate shell expansion, check permissions or authorize execution.

Even matching snapshots can omit environment differences, wrapper behavior or changed files. Recheck those separately. Without Python, compare fields manually using the same rules.
