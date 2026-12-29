---
name: git-forgejo
description: "Use for Git commits, branches, merge conflicts, pull requests, releases and Forgejo repository operations. Trace a failed push mirror or diverging history. „De ce nu se sincronizează repository-ul pe GitHub?” For a failing CI job or runner use forgejo-actions."
---

# Git and Forgejo

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Use Git on Windows, Linux or macOS. Inspect repository attributes, line endings, filename case and executable modes before staging. Check which SSH client, agent and known-hosts store the actual Git process uses.

For a matching case, see [Classify an interrupted push when the remote has moved](references/advanced.md).

**One remote name can send to multiple destinations.** Before a scoped push inspect the effective push URLs locally with `git remote get-url --push --all REMOTE`. Keep raw values out of logs. Verify host, owner, repository and destination ref for each. If any target is outside scope, use only a verified single destination. Do not edit the remote configuration as a side effect. Verify the canonical branch ID separately from any downstream mirror.

Check the Git executable and existing transport on the workstation. Missing repository access requires identity verification. If a program is missing, follow the missing dependency rule in `safe-mode`.

Start from the requested outcome. Identify which remote accepts writes, which branch receives them, the review policy and which destinations are mirrors. Read repository instructions. Keep credentials out of displayed URLs and logs.

## Inspect without disturbing work

- Locate the checkout with `git rev-parse --show-toplevel`. Inspect `git status -sb`, `git branch -vv`, `git remote` and the relevant staged and unstaged diffs separately. Check for detached HEAD, unfinished merges/rebases, ignored generated files and submodules.
- Fetch the verified source before deciding how to integrate. For a tracked branch run `git rev-list --left-right --count HEAD...@{upstream}` with the revision argument quoted for the shell. Left counts local-only commits, right counts upstream-only commits. Missing upstream means identify the intended branch first.
- Behind only and compatible working tree → fast-forward only. Ahead only → review exactly what would ship. Both nonzero → inspect both histories and reconcile through project policy. When a runner commits generated files, fetch those commits before regenerating against the combined sources.
- For conflicts inspect each side and the common base, resolve the intended behavior, regenerate derived files and retest. Check `git diff --name-only --diff-filter=U` and inspect the staged result. Preserve independent edits. Avoid blanket checkout, reset, clean or force-push.

## Publish and prove

1. Stage intended paths or hunks only. Review `git diff --cached --stat`, the actual staged patch and `git diff --cached --check`. Check for secrets, private inventories, unrelated staged work and oversized artifacts. Stop publication on unexpected material.
2. Follow the approved direct-push or pull-request path. Verify the base, head, required checks and actual merged revision. For release requests establish the exact commit, tag ownership and artifact digests before publishing. Preserve immutable release tags.
3. For an ambiguous push result, query `git ls-remote REMOTE refs/heads/BRANCH` with verified arguments. Compare the full ID with the intended revision. A newer remote may already contain the change. Fetch and check ancestry before retrying.
4. To undo published work, prefer a reviewed revert on the authoritative branch. Verify the downstream release separately. A Git revert cannot undo a data migration.

For a new mirror or inconsistent GitHub content, follow [mirror verification](references/mirrors.md). Return the authoritative commit, PR/check state, replica evidence and any unresolved discrepancy.

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a Git maintainer and an independent history and publication reviewer.
