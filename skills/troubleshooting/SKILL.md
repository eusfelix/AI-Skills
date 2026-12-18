---
name: troubleshooting
description: Diagnose a reproducible or intermittent failure when the responsible component is unclear. Compare hypotheses using bounded observations, isolate the cause, verify recovery, and route known component-specific problems to the appropriate domain skill.
---

# Troubleshooting

1. Capture the symptom, observed versus expected behavior, exact error, environment, scope, onset, most recent change and a measurable healthy result. Determine if the issue is reproducible and distinguish stale evidence from current observations.
2. Map the path from the failing entry point through its dependencies. Check the nearest known-good point and the first known-bad point. If the component is already known, load the appropriate domain skill.
3. Rank plausible hypotheses by evidence and impact. For each, choose a low-cost observation that discriminates between alternatives. Change one variable at a time. Preserve failure evidence before reset or retry, and keep diagnostic collection scoped.
4. Apply the smallest authorized reversible correction. For sensitive effects, state target, effect, expected disruption, verification and recovery, then obtain concrete authorization. Do not repeatedly retry an uncertain write without checking actual state.
5. Re-run the original failed operation, check adjacent functionality and review recent errors. Report the established cause or remaining hypothesis, what changed and what was verified.

Use `safe-mode` to respect the selected session mode. Use the [expert-team contract](references/expert-team.md) with a system diagnostics specialist and independent evidence/recovery reviewer.
