---
name: troubleshooting
description: "Use when an intermittent failure crosses components and the cause is unknown. Reproduce the symptom, compare healthy and failing paths and isolate the first broken dependency. „Uneori pică tot și nu știm de unde să începem diagnosticul.” Switch to the relevant specialist once the failing layer is known."
---

# Troubleshooting

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Identify both the affected system and the shell running the probe. Match timestamps and paths across Windows, Linux, macOS, VMs and containers. Reproduce in the failing environment when possible.

For a matching case, see [Separate two faults hidden behind one symptom](references/advanced.md).

**A failure disappears when observed.** Record what instrumentation changes, such as timing, cache warmth, permissions or concurrency. Compare a bounded sequence with and without the probe under the same input. If logging prevents reproduction, prefer existing counters or a low-impact trace. A non-reproduction is meaningful only with the number of attempts and the conditions stated.

## Reduce uncertainty one test at a time

Write down the exact failing operation, one comparable success and the last time each was observed. Use a compact working table of hypothesis, predicted observation, actual observation and next action. Drop explanations contradicted by the latest result.

- Reproducible → choose a boundary halfway along the path and compare inputs and outputs on either side.
- Intermittent → correlate failures by request ID, instance, version, time and workload. Compare the rate per instance with denominators. A single successful retry cannot establish recovery.
- Only one environment fails → compare effective configuration, identity and dependency versions. Change one variable in an isolated reproduction.
- Outcome unknown after a write → inspect authoritative state and pending work before retrying.

Example. Every fourth request fails after a rollout. Compare failures per backend with request counts and the deployed revision. If one backend accounts for the failures, inspect its effective settings and dependencies. Re-test across all serving backends under comparable load.

## Investigation sequence

1. Capture the symptom, observed versus expected behavior, exact error, environment, scope, onset, most recent change and a measurable healthy result. Determine if the issue is reproducible and distinguish stale evidence from current observations.
2. Map the path from the failing entry point through its dependencies. Check the nearest known-good point and the first known-bad point. If the component is already known, load the appropriate domain skill.
3. Rank plausible hypotheses by evidence and impact. For each, choose a low-cost observation that discriminates between alternatives. Change one variable at a time. Preserve failure evidence before reset or retry, and keep diagnostic collection scoped.
4. Apply the smallest authorized reversible correction. For sensitive effects, state target, effect, expected disruption, verification and recovery, then reuse existing authorization and ask only for missing scope under the selected mode. Do not repeatedly retry an uncertain write without checking actual state.
5. Re-run the original failed operation, check adjacent functionality and review recent errors. Report the established cause or remaining hypothesis, what changed and what was verified.

Use `safe-mode` to respect the selected session mode. Use the [expert-team contract](references/expert-team.md) with a system diagnostics specialist and independent evidence/recovery reviewer.
