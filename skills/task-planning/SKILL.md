---
name: task-planning
description: "Turn a multi-step project into a plan with milestones, dependencies, parallel work, blockers and acceptance checks. „Fă un plan pe etape. Ce putem face în paralel și ce ne blochează?” Use when the goal is known but the order of work is unclear. For choosing an option use decision-making."
---

# Plan dependent work

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use when a known goal needs sequencing across multiple deliverables. For a routine action, proceed directly. Planning alone gives no authority to execute.

For a matching case, see [Recalculate the critical path with one shared specialist](references/advanced.md).

**Plan backward from the last safe rollback.** Reserve the time to detect failure, decide, restore and verify recovery before scheduling more forward work. In a 60-minute window, 8 minutes to detect and decide, 15 to restore and 7 to validate leave 30 minutes for the forward change. Name who stops the work and what signal triggers the fallback. Recalculate when any stage slips.

The optional plan validation helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

1. State the target, definition of done, exclusions and constraints. Work backward from a concrete acceptance check. List only steps that produce an observable output or retire a material risk.
2. Give each step a short ID, deliverable, prerequisite IDs and completion evidence. Add an owner or estimate only if known. Separate an actual dependency from a preferred order. If A needs B and B needs A, split out the missing prerequisite or flag the cycle.
3. Identify the first unblocked steps. Parallelize only independent work. Check shared writers, operator time, locks and limited capacity even when no dependency exists on paper. Use the longest dependent path as a lower bound only when durations are known.
4. Before consequential work identify a checkpoint, stop condition and recovery path. Place validation before widening scope. Separate publication from preparation. An irreversible step needs explicit impact analysis.
5. If execution is in scope, update status from evidence. Recompute downstream steps when something slips. Mark blocked work with its specific blocker and continue unrelated work. Finish with the next feasible action and any remaining decision.

## Example

For a release, A builds an artifact, B tests that exact artifact, C drafts notes independently and D publishes only after B and C. Failed B blocks D. A new artifact invalidates the old test result. Drafting can continue.

For complex dependency lists, optionally use the [offline checker](references/checker.md) to catch cycles, missing prerequisites and inconsistent status. It never schedules or executes tasks.

## Working boundaries

Use `safe-mode` for consequential actions. On Windows, Linux and macOS, follow the [expert-team contract](references/expert-team.md) with a delivery planner and a reviewer of dependencies, capacity and recovery. Reuse the existing team across related tasks.
