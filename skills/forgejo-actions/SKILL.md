---
name: forgejo-actions
description: "Debug Forgejo Actions CI when a job stays pending, a Docker runner cannot find Python during setup or an artifact is missing. Check workflow YAML, labels, toolchains and publication steps. „Runnerul nu găsește Python și jobul rămâne blocat.” For Git history and mirror sync use git-forgejo."
---

# Forgejo Actions and runners

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Separate the workstation, runner host and job environment. Inspect `runs-on`, the executor, container OS and selected shell. Shell examples for a Linux job run there even if the workflow is edited from Windows or macOS.

For a matching case, see [Stop an older run from publishing over a newer release](references/advanced.md).

**A tool exists on the runner but the step cannot find it.** Check whether the step runs in the job image, a separate action container or the host shell. In that exact context inspect OS, architecture, selected shell and one executable lookup. Distinguish a missing binary from a version unavailable in a setup cache. For an unsupported image, propose a compatible pinned job image or its native package. Verify the interpreter and required imports in the consuming step, including a cold run.

Offer to add a genuinely missing prerequisite in the consuming job image or workflow, within the authorized repository. Do not change the runner host by default. Verify the version inside the consuming step after approval.

Identify the repository, event, ref, workflow path, run ID and failing commit. Compare the job with the last successful run on the same runner class. Recover the first failing step and exit status before editing YAML. Redact logs.

## Pick the failing layer

| Symptom | First check | Decision |
| --- | --- | --- |
| No run | Workflow under .forgejo/workflows, Actions enabled, event, paths, branch filters and YAML | Verify which revision defines this event |
| Queued | Runner online, eligible repository scope, capacity, exact runs-on label | Compare with a successful job on that instance |
| Setup or checkout failure | Job image pull, architecture, DNS, CA trust, clone URL reachability, checkout action runtime | Test from the failing execution context |
| Tool unavailable | OS, architecture, user, PATH and actual interpreter inside the step | Use the [container recipe](references/container.md) |
| Green job, missing file | Working directory, output path, artifact upload, retention and consumer revision | Download the exact run artifact and check its contents |
| Push denied or racing | Event trust, token scope, protected ref, remote head | Follow [publication rules](references/publish.md) |

Keep the Forgejo server, runner service, container engine and job filesystem distinct. A runner label can map to a host or an image. Inspect the mapping before assuming a distribution or package manager. Confirm server, runner and action compatibility for version-sensitive syntax.

## Prove the fix

Reproduce the narrow failure in the matching image when possible, then run the changed job under the intended event. Verify step exit, tests, artifact contents and revision. If publishing, verify that a second build at the published revision produces no generated diff. Report the first failing layer, evidence, minimal correction and the run or local evidence that proves it.

[Runner guide](https://forgejo.org/docs/latest/admin/actions/runner-installation/) · [Actions security](https://forgejo.org/docs/latest/user/actions/security/)

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a CI maintainer and an independent runner isolation and release reviewer.
