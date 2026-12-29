---
name: business-analysis
description: "Compare supplier offers, costs, margins, cash impact and unit economics. Calculate break-even and test how assumptions change the decision. „Care ofertă e mai rentabilă?” or „Cum se schimbă pragul de rentabilitate dacă avem costuri lunare diferite?” For choosing a target market use business-strategy. Skip simple arithmetic."
---

# Business analysis

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Calculations work on any OS. In the examples use the installed Python 3 launcher (`py -3` or `python` on Windows, `python3` on Linux and macOS). Pass decimal amounts with a dot regardless of spreadsheet locale.

For a matching case, see [Model stepped costs and a false break-even point](references/advanced.md).

**Averages hide an impossible sales mix.** Normalize to one feasible bundle before rounding. If A contributes 8 and B contributes 2, a fixed 1:3 mix contributes 14 per four units. Fixed cost 29 needs three bundles, hence nine units of B. A capacity of eight B rules it out even if total capacity exceeds twelve. Report the binding constraint and check the previous whole bundle.

The optional break-even helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

## Turn the question into a checkable decision

Build a small input table with value, unit, period, population, source and uncertainty. Compare on the same currency, tax basis and service level. Mark a missing denominator as unknown. Reconstruct the baseline before forecasting an alternative.

| Question | Calculation | Cross-check |
| --- | --- | --- |
| Which offer costs less? | Setup + recurring × periods + usage + exit costs | Solve where total cost lines cross and test either side |
| Is the service viable? | Contribution = unit price less variable cost. Round fixed cost / positive contribution up to whole customers | Compare against demand and deliverable capacity |
| Did conversion improve? | Successful eligible events / eligible opportunities | Compare matched cohorts, report percentage points and relative change separately |
| What changed in revenue? | Sum price × quantity per segment in both periods | Reconcile segment differences to the total and inspect shifts in mix |

Use the [offline break-even calculator](scripts/break_even.py) for a single offer with constant monthly assumptions. Run with Python 3, for example `python scripts/break_even.py --price 120 --variable 70 --fixed 600 --capacity 10` from this skill directory. It reports 12 customers needed and a loss of 100 at full capacity. Test the most uncertain input again at a credible adverse value. Show what reverses the decision.

When capacity is the bottleneck, calculate the minimum viable unit price as variable cost + fixed cost / positive capacity. Round **up** to the allowed price increment and multiply back. With 36 plans, 69 variable cost each and 800 fixed, a price of 91.22 misses by 0.08. At 91.23 the surplus is 0.28. This only covers modeled costs at full capacity. Test lower utilization before recommending a price.

## Decision brief

1. Define the decision, decision owner, objective, time horizon and constraints. Identify stakeholders and explicit success criteria. Confirm units, currency, dates and data scope before calculating.
2. Separate observed inputs from assumptions. Check missing denominators, outliers, overlap, one-time versus recurring costs, and whether values are comparable. Use a reasonable provisional assumption when reversible; state it.
3. Compare feasible alternatives using the relevant criteria. Include the baseline when meaningful. Quantify cost, benefit, risk, time, resource needs and sensitivity to key uncertainties. Avoid false precision; derive calculations from visible inputs.
4. Present the decision in a concise comparison table or structured analysis. Explain the strongest trade-offs, uncertainty and evidence needed to resolve them. Provide traceable calculations and identify dependencies.
5. Reconcile totals and verify that the recommendation matches constraints. Deliver the requested format and concrete next decision or action.

Use `safe-mode` for purchases, publication, commitments, sensitive data or other external writes, honoring the selected session mode. Use the [expert-team contract](references/expert-team.md) with a business analyst and independent assumptions/calculation verifier.
