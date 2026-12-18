# Forgejo to GitHub

## Establish direction

Record source repository, public destination, branch filter, sync-on-push preference and periodic interval. Inspect both histories and the visibility of prior commits, tags, automation files and author metadata before enabling public replication. A branch filter alone cannot sanitize history. Resolve divergent destination work before enabling a mirror that can overwrite refs.

For an authorized new empty destination, avoid generating an initial README. In Forgejo repository settings, choose a push mirror and the actual destination clone URL. For SSH use the mirror's own public key as a repository-scoped deploy key with write access at the destination through the authorized credential workflow. Keep private material at the source. Never embed a token in the URL or disable host verification. Trigger a sync and check its result.

## Find the stale layer

1. Read the source and destination branch IDs independently. A queued sync or a green build alone proves little. If unequal, compare the configured branch filter, latest successful sync time, error, destination rules, write permission and outbound connectivity from the mirroring service. The runner may use another network.
2. If the destination is ahead, compare ancestry and inspect the new commit before writing anywhere. For a moving branch verify the intended commit is included and the relevant files still match.
3. For equal IDs and stale raw content, request a file by immutable commit URL, then compare the branch URL and client cache. For HTTP skill catalogs, fetch the actual index.json and an affected file. A directory URL may return 404 even when individual files work.
4. Confirm the expected content and client-visible version. Report which layer still lags. A failed mirror is repaired at its source unless the user changes the publication policy.

[Forgejo mirror documentation](https://forgejo.org/docs/latest/user/repo-mirror/) · [Git push behavior](https://git-scm.com/docs/git-push)
