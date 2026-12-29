---
name: skill-orchestrator
description: "Select skills on request or when a mixed task needs multiple specialists. Skip single-domain work. Identify the primary skill, decide which companions to load and in what order, and avoid overlapping instructions. „Ce skill-uri aleg pentru sarcina asta și cum le combin?” For writing a new skill use skill-creator."
---

# Select skills for a mixed request

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use for explicit routing questions or genuinely mixed tasks. Skip orchestration when one obvious skill covers the work. This guide helps select procedures. It does not install skills, change client configuration or enable automatic loading.

For a matching case, see [Route a partial job without loading every helper](references/advanced.md).

**A companion is missing.** Route by the next observable deliverable. A missing helper may leave an independent manual check available. Carry that check as a stated fallback and label what remains unverified. If a distinct capability is essential, identify the exact gap before offering setup. Never claim an unavailable skill ran. For a routing-only request, stop at the recommendation even when the example mentions deployment.

1. Extract the requested outcomes and verbs. Identify the platform only when evidence supports it. A product mentioned in an example may be incidental. “Rewrite a message about spam” and “fix outgoing spam” need different expertise.
2. Inspect available names and descriptions. Choose the most specific skill for the primary outcome. Select a companion only if it owns a distinct check, artifact or risk. For a small context window start with one and load another at the handoff. Never assume an unavailable skill ran.
3. Order work by what each step needs. Pass the minimum verified facts, remaining uncertainty and permitted effects to the next step. Reuse the same session mode, operator and review team. Do not recursively invoke this router, launch one team per helper or let a helper expand scope.
4. If candidates overlap, prefer the one whose output solves the immediate problem. If the choice depends on missing evidence, identify the single distinguishing observation. Proceed with shared safe work. If none fits, use ordinary capabilities and disclose any material gap.
5. For a routing-only request return the primary ID, optional companion, order and reason. Stop there. During actual work verify the user's end result once across the handoff.

## Examples with this catalog

| Request | Selection |
| --- | --- |
| Runner cannot find Python in a Docker job | `forgejo-actions` if Forgejo is confirmed. Add `docker` only if evidence implicates image construction or the engine. |
| Diagnose rejected mail and write a Romanian customer reply | `mail-server-management` establishes verified impact, then `romanian-language` shapes the reply without adding promises. |
| Create a skill about invoice reconciliation | `skill-creator` leads. Consult `billing-automation` for domain details. Do not change invoices. |

Confirm these IDs exist locally before use. Domain guidance remains primary. Apply `safe-mode` where relevant even when it is absent from the topic shortlist.

## Working boundaries

Use `safe-mode` for consequential actions. On Windows, Linux and macOS, follow the [expert-team contract](references/expert-team.md) with a routing specialist and an independent reviewer checking unnecessary loading and scope. Reuse the existing team across related tasks.
