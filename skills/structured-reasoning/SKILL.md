---
name: structured-reasoning
description: "Use when several constraints interact, requirements conflict or a conclusion depends on a hidden assumption. Break down the problem, test competing interpretations and find a counterexample. „Descompune problema. Cerințele se contrazic?” For choosing between feasible options use decision-making."
---

# Structured reasoning

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use when the difficulty is understanding which conclusions follow from several constraints. Keep the domain skill in charge of specialist facts. Skip this workflow for a direct lookup, standard calculation or routine fix.

For a matching case, see [Disprove a plausible plan with a minimal conflict](references/advanced.md).

**A percentage has more than one possible base.** Write each constraint using its own reference quantity and unit. Example: adding 20% to a cost of 100 gives 120. A margin of 20% of selling price instead requires 125. Substitute each candidate into the original condition. If two interpretations survive, give the conditional outcomes and identify the one missing definition.

## Test what must be true

1. State the question as one checkable outcome. Fix the time window, scope, units and meaning of ambiguous terms such as “available” or “all”. Separate hard requirements from preferences.
2. Map only the relationships that affect the answer. Mark what is observed, what is required and what is merely assumed. Look for a missing denominator, shared bottleneck, excluded case or circular dependency.
3. Check feasibility before optimizing. Try a small concrete example that satisfies every constraint. Then try to break the proposed conclusion with an extreme case or counterexample. One counterexample can refute a universal claim. One passing example cannot prove it.
4. If constraints clash, identify the smallest conflicting set you can justify. Explain what would have to change. Never silently relax a hard limit. If two interpretations yield different answers, give the conditional outcomes and the one fact that selects between them.
5. Present the conclusion first, followed by the decisive calculation or evidence and any remaining assumption. Keep intermediate scratch work private. If several feasible paths remain and a choice is requested, hand off to `decision-making`.

## Example

Two rooms each seat six. Ten guests must attend together in a single room. Total capacity is twelve, but the largest usable room holds six. The request is infeasible under the single-room constraint. A third six-seat room still fails. A room seating ten would work. Splitting the group requires changing the requirement.

**Check before answering.** Does your example satisfy the original wording, including every “each”, “at least”, “simultaneously” and “except”?

## Working boundaries

Use `safe-mode` for consequential actions. On Windows, Linux and macOS, follow the [expert-team contract](references/expert-team.md) with a problem decomposition specialist and a reviewer looking for counterexamples. Reuse the existing team across related tasks.
