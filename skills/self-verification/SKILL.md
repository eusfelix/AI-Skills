---
name: self-verification
description: "Double-check a critical result or audit a proposed answer against the original requirements on request. Independently verify calculations, units, artifacts, tests and missed edge cases. „Verifică din nou rezultatul și calculele înainte să spui că e gata.” For unsupported factual claims use anti-hallucination."
---

# Verify a proposed result

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use for a requested second pass, a disputed result or a consequential completion claim. Start with the original request and the actual artifact. A previous assistant's summary is a claim to test.

For a matching case, see [Check whether the test can actually catch a wrong result](references/advanced.md).

**A round trip can reproduce the same bug.** If writer and reader share a conversion routine, passing a round trip can hide a consistent unit error. Inspect one serialized value against an independently computed example and an external consumer where available. Include a known bad fixture. If the check accepts that fixture, report the verification gap and repair the check before trusting the output.

## Find a failure that would change the verdict

1. Extract the material acceptance criteria, including exclusions. Match each to observable evidence on the correct version, target and date. Mark missing evidence as unverified. Separate delivery, correctness and side effects.
2. Select an independent check. Recompute from raw inputs using a different identity, read the saved artifact through its consumer, or compare the final state with a reference. Repeating the same command can confirm reproducibility while preserving the same mistake.
3. Check a boundary or negative case that the original success might hide. When possible, use a harmless synthetic failure to prove the check can fail. Inspect skipped tests, warnings, stale output and partial batches.
4. If evidence disagrees, isolate the first mismatch. Fix it only within scope and rerun affected checks. Never repeat an uncertain payment, deployment or write merely to get a clearer result.
5. Return **verified**, **failed** or **unverified** per material claim, with the shortest useful evidence and the consequence of any gap. Never upgrade partial verification to full completion.

| Claim | Cross-check |
| --- | --- |
| “The price fell 20%” | Compare the absolute change to the original price, then reconstruct the final amount. |
| “All records were copied” | Compare stable IDs in both directions, duplicates and representative values. Counts alone miss substitutions. |
| “The fix shipped” | Match the tested revision to the deployed revision and the affected behavior. A build log alone proves less. |

Example. Source IDs are A, B, C. Exported IDs are A, B, B. Both counts are three. Report failure with C missing and B duplicated. Check the corrected export again before accepting it.

## Working boundaries

Use `safe-mode` for consequential actions. On Windows, Linux and macOS, follow the [expert-team contract](references/expert-team.md) with a result auditor and an independent reviewer of test coverage and failure cases. Reuse the existing team across related tasks.
