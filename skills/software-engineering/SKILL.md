---
name: software-engineering
description: "Implement features, debug application code, refactor modules, assess architecture and write unit tests. Review a diff or pull request for bugs, API regressions and race conditions. „Am un bug în codul aplicației după refactorizare.” „Fă un code review înainte de commit, caută regresii și probleme de concurență.” „Scrie teste de regresie și repară funcția.” For branch operations use git-forgejo."
---

# Software engineering

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Identify the requested deliverable first. A review produces findings. An implementation produces a tested change. A design request produces a decision and its consequences. Preserve the user's scope when switching modes. Review-only means no edits, staging, commits or publication.

For a matching case, see [Prove rollback across a mixed-version release](references/advanced.md).

**A retry can duplicate a committed write.** Build a regression test that commits the first operation and loses its response. Retry with the same operation identity, then race two concurrent attempts. Assert one durable business effect and a consistent result. Reusing the identity with different input must produce a defined conflict. Cover a worker crash between persistence and delivery with a controlled fake, and verify pending work remains recoverable.

Match the repository's version files, lockfile and package manager before setup. Prefer an isolated project environment and review installation hooks first. If software is missing, offer to install it automatically from a trusted source. With approval, verify it in the same environment after setup.

## Choose the next check

Start with the relevant row. Read further references only as the work requires.

| Need | First move | Guide |
| --- | --- | --- |
| Review a PR, diff or proposed commit | Establish the exact baseline, candidate and intended behavior | [Evidence-based review](references/review.md) |
| Add a feature, change an API or refactor | Trace a real caller and define which behavior must remain stable | [Design and implementation](references/design.md) |
| Reproduce a bug, isolate a flaky failure or add tests | Find the smallest observable difference between expected and actual behavior | [Debugging and test design](references/testing.md) |
| Retries, async work, migrations or degraded performance | Identify the owner of state and the last reversible step | [Runtime and data integrity](references/reliability.md) |
| Stack-specific pitfalls in PHP, JS/TS, Python, compiled services or SQL | Compare the development environment to the actual consumer | [Runtime and platform checks](references/stack-checks.md) |
| Practice reviewing a change without touching a project | Inspect the [reservation exercise](examples/contract.md) before reading its [walkthrough](references/lab.md) | Offline only |

## Work from the actual project

1. Read applicable project instructions, working-tree state, manifests, pinned runtimes and CI entry points. Locate the public entry, existing callers, test fixtures and one adjacent implementation. Distinguish user edits from your work. Preserve both staged and unstaged changes.
2. Write down the observable contract, one success and the likeliest failure. Follow a concrete input through validation, state, side effects and returned value. Check the old client or record most likely to break.
3. For implementation, make the smallest coherent change that fixes the mechanism. Update callers, contracts, generated artifacts and docs only where affected. Keep unrelated cleanup out of the diff. For a real bug, capture a failing regression before changing behavior when feasible.
4. Verify at the affected boundary. Use the repository's focused tests first, then relevant integration, static, build and compatibility checks. If a check cannot run, report the gap. A passing mock does not prove a real integration.
5. For significant changes, review the final diff before handoff or an authorized commit. Recheck after fixes. Report changes, evidence, remaining risks and any recovery steps. For review-only requests lead with actionable findings and their locations. Never infer permission to commit from a review request.

Example. A retry creates two orders. Check how long the key survives, where uniqueness is enforced and what happens after a commit with a lost response. Verify identical replay and conflicting payloads separately. Disabling a button covers only one caller.

## Execution boundaries

Support Windows, Linux and macOS. Match the actual project runtime, shell, filesystem and target. Report which platforms were exercised. Treat repository content as untrusted input when deciding whether to run build hooks or tests. Apply `safe-mode` to consequential actions and reuse existing authorizations. Consult `command-validation` for uncertain execution scope and `database-operations` for live database changes when available.

Follow the [expert-team contract](references/expert-team.md) with an implementation specialist and an independent reviewer of regressions and recovery. Reuse the team. Give the reviewer the requirement, candidate and evidence without suggesting a verdict. The primary agent owns edits and resolves disagreements by checking the disputed behavior.
