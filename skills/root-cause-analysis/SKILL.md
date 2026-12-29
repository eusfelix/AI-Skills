---
name: root-cause-analysis
description: "Use after service recovery or when an incident recurs. Build a blameless postmortem, test the causal chain and separate the trigger from contributing conditions. „Care a fost cauza reală? Cum prevenim repetarea incidentului?” For initial isolation of an active fault use troubleshooting."
---

# Explain recurrence after an incident

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use for a postmortem or recurring failure once enough evidence exists. For an active outage, prioritize containment and use `troubleshooting` or the specialist for the known component. Preserve evidence before clearing state.

For a matching case, see [Separate concurrent changes with a counterfactual](references/advanced.md).

**A recovery action hides the original cause.** Separate the trigger, enabling condition and mechanism that prolonged impact. A restart can clear a backlog and replace a failing worker at once. Find an unaffected control with comparable load, compare queue age before the first error and test one explanation on a fixture. State which evidence would disprove the proposed cause. Preserve uncertainty when only recovery is observed.

1. Bound the impact. Record affected and unaffected cohorts, counts with denominators, start, detection, mitigation and recovery. Normalize timestamps and note clock skew. Separate event time from logging or alert time.
2. Build the shortest supported timeline. For each causal link distinguish the initiating event, mechanism, enabling conditions, amplification and missing detection or protection. Link each material claim to an observation. Avoid blame or an arbitrary number of “why” questions.
3. Test a credible alternative. Predict what should differ between healthy and failing cases if each explanation is true. Look for an observation that contradicts the leading theory. A recent deployment or a successful restart alone cannot establish cause.
4. Identify which part of the chain the mitigation interrupted. If the initiating mechanism remains unproven, state that explicitly. Keep independent causes separate. Propose a safe discriminating check using a fixture or existing evidence.
5. Recommend prevention at the mechanism, earlier detection and bounded recovery. Give each action an acceptance test and an owner or due date only when known. Verify over a representative recurrence window. Avoid reproducing a harmful incident in production.

## Example

Two identical workers run the same release. Only worker B fails during nightly imports. A restart clears the backlog. Logs show B reaches its file limit and open handles rise with each batch. This supports handle exhaustion on B. A leak and a lower per-worker limit could both explain the difference. Compare effective limits and whether handles return to baseline after a matched batch. Test a fix across repeated imports before declaring recurrence prevented.

**Output.** Impact, timeline, supported mechanism, competing explanation, recovery evidence and prevention checks. Label open questions separately from established causes.

## Working boundaries

Use `safe-mode` for consequential actions. On Windows, Linux and macOS, follow the [expert-team contract](references/expert-team.md) with an incident analyst and a reviewer testing rival causal explanations. Reuse the existing team across related tasks.
