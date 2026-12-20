# Compare two file inventories offline

From this skill folder run the [planner](../scripts/plan_transfer.py) against the [sample](../examples/transfer.json). Use Python 3.10+ as python3 or py -3 where appropriate.

```text
python -B scripts/plan_transfer.py examples/transfer.json
```

Choose upload for local to remote, download for the reverse. Include only regular files in the exact approved subtree, using relative forward-slash paths, byte counts and lowercase SHA-256 or null. Use sanitized paths in shared examples. Do not include credentials. Set complete to true only after checking both listings, exclusions, hidden items, permissions, pagination and stability. Check existing directories, links, ownership, path length and space separately.

The planner conservatively rejects traversal, Windows device names, case or Unicode collisions and file-versus-directory conflicts. It cannot verify the supplied listing or server semantics. There is no network access, local file comparison, overwrite, automatic resume or delete action.

In the sample, identical logo bytes can be skipped. The new guide needs staging and verification. Preserve the destination-only photograph. The stylesheet differs despite equal size. The index lacks a destination digest. Review both before choosing a trusted version. The sample exits 1 intentionally. Exit 0 means no comparisons blocked, 1 means unresolved collisions in content and 2 means invalid or incomplete inputs. New bytes counts only new files. It excludes retransmissions, verification reads and replacements.
