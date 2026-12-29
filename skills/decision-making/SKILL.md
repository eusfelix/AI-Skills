---
name: decision-making
description: "Choose between concrete options under competing priorities. Compare cost, risk, time and reversibility, reject infeasible choices and explain when the recommendation changes. „Ce variantă alegem dacă ne preocupă riscul și timpul de revenire?” For supplier economics use business-analysis."
---

# Choose between options

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use when the user needs a recommendation across competing priorities. For standalone cost calculations or market strategy use the corresponding business skill. A recommendation by itself authorizes no purchase or change.

For a matching case, see [Compare options when forecast probabilities are unknown](references/advanced.md).

**Decide whether more evidence is worth buying.** If a reversible choice is available, bound the value of the next experiment. With reliable probabilities compare expected loss before and after the test, including delay. Even a perfect test cannot save more than the expected loss it could prevent. Without probabilities use scenario bounds and identify which result would actually switch the decision.

1. Identify the outcome, time horizon and who bears the impact. Separate nonnegotiable constraints from preferences. Keep the current approach as a baseline if it is viable. Do not invent a deadline, budget or preference.
2. Screen every option against the same hard constraints. Eliminate a proven violation. Mark missing evidence as unresolved, never as a pass. If nothing qualifies, identify the smallest constraint or information gap to revisit.
3. Compare remaining options on the same units, horizon and assumptions. Include implementation effort, recurring cost, failure impact, rollback time and dependencies only where relevant. Check whether an option is worse on every relevant measure. Avoid scoring the same risk twice.
4. Test sensitivity. Vary the most uncertain input over a plausible range or derive the threshold where the preferred option changes. Use weights only when grounded in user priorities. Without them, give conditional recommendations. A cheap reversible trial may resolve uncertainty.
5. Recommend one option when the evidence supports it. State the decisive tradeoff, condition that would reverse the choice and the next check. If alternatives tie, say what information would actually change the outcome.

## Example

A costs 100 units per month with a tested 45-minute recovery. B costs 135 with a tested 10-minute recovery. A firm 15-minute recovery requirement excludes A regardless of price. If the limit becomes 60 minutes and both satisfy every other constraint, A saves 420 units per year before switching costs. A one-time switch costing 500 erases those savings over a one-year horizon.

Use a short comparison table for multiple criteria. Keep unknown values visible. Separate the proposed decision from any later execution plan.

## Working boundaries

Use `safe-mode` for consequential actions. On Windows, Linux and macOS, follow the [expert-team contract](references/expert-team.md) with a decision analyst and a reviewer checking assumptions, reversibility and sensitivity. Reuse the existing team across related tasks.
