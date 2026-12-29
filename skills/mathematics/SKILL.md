---
name: mathematics
description: "Use for a proof, counterexample, equation, optimization, probability or statistics problem that needs reasoning and verification. Check domain restrictions and edge cases. „Rezolvă ecuația și verifică soluțiile reale.” Skip trivial arithmetic. For comparing commercial offers use business-analysis."
---

# Mathematics

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

No OS-specific software is required. Keep intermediate values exact where feasible. State decimal conventions, units and rounding when transferring results between software or locales.

For a matching case, see [Check conditional probability with a count table](references/advanced.md).

**Check solutions against the original domain.** Write domain restrictions before canceling factors, squaring or taking logarithms. Label any step that only gives a necessary condition. For √(x + 2) = x, nonnegativity requires x ≥ 0. Squaring yields 2 and −1 as candidates. Substitution retains only 2. Finally check whether any excluded case was lost through division.

## Choose the proof or calculation

| Task | Start with | Typical invalid shortcut |
| --- | --- | --- |
| Equation or inequality | Restrictions on denominators, roots, signs and endpoints | Dividing by a possible zero, squaring without checking candidates |
| Universal statement | Small and extreme instances, then an argument covering the full domain | Inferring a proof from samples |
| Probability | Explicit sample space, conditioning event, dependence and replacement | Reversing conditional probabilities |
| Optimization | Feasible set, boundaries, stationary points, integer constraints | Reporting a local optimum as global |
| Statistics | Sampling unit, missingness, uncertainty and comparison design | Treating repeated measurements as independent subjects |

Example. Solve √(x+2) = x. The right side must be nonnegative. Squaring gives candidates 2 and −1. Substitution accepts only 2. State the excluded branch so the answer is reproducible.

For numerical work keep extra precision until the end. Substitute back, test a different scale or compute a residual. An unstable result needs a sensitivity bound or a narrower claim.

## Solution checks

1. Translate the problem into precise variables, domain, assumptions and target. Clarify ambiguous definitions only if they change the solution. Check for impossible or missing constraints.
2. Choose a method appropriate to the structure: algebra, combinatorics, case analysis, induction, contradiction, optimization, or numerical computation. Preserve exact values when possible and document approximation assumptions.
3. Work systematically. Justify non-obvious transformations, branch conditions and excluded values. Handle boundary cases, degeneracies and counterexamples. Avoid circular proof and unverified generalization.
4. Verify the result independently using substitution, alternative derivation, limiting behavior, dimensional analysis or a small reproducible numerical check. For numerical results, report precision and error if consequential.
5. State the result in the requested format, with sufficient explanation to verify it. If a claimed statement is false, supply a counterexample or corrected claim.

Use `safe-mode` when computation requires sensitive external effects or access, honoring the selected session mode. Use the [expert-team contract](references/expert-team.md) with a mathematics specialist and independent solution verifier.
