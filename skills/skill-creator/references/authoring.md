# Authoring and audit decisions

## Design from requests

Before writing, capture the intended outcome and a few representative requests. Identify which facts a general agent would not know: a local schema, an API contract, a fragile command sequence, an output template or a domain-specific failure. Those facts are the skill's value. Generic advice such as “be accurate” adds little unless tied to a concrete verification method.

Frontmatter is selection metadata. Prefer “Find and inspect Google Cloud catalog entries and metadata” to “Expert assistant for all data tasks.” Keep enough boundaries to prevent a likely collision with another skill, without exhaustive exclusions. A good skill may activate implicitly when relevant; explicit-only invocation is a user preference, not a substitute for authorization at the point of an external action.

## Choose the right instruction strength

| Situation | Instruction style |
|---|---|
| Several sound approaches exist | Outcome, tradeoffs and selection criteria |
| Preferred, repeatable workflow | Short sequence with adaptable parameters |
| Wrong order can cause lockout/data loss | Exact preconditions, protection, validation and recovery |
| Commands differ by version or environment | Detect relevant facts first; route to supported variants |

Avoid universal procedures derived from one incident. Label verified environment facts with the date/version and recheck facts that may change. Preserve real operational invariants when shortening an existing skill. A one-line “use best practices” is not a replacement for a needed recovery procedure.

## Structure for selective reading

Keep shared purpose, mode selection and essential rules in `SKILL.md`. Link a reference where it becomes relevant and say when to load it. Keep large schemas, uncommon operations and platform-specific examples in references. For this user's skills, even a short entrypoint includes the required expert-team reference; the initializer bundles it automatically. Assign concrete specialties and honor its non-recursive child-reviewer branch.

Add a script when deterministic logic would otherwise be rewritten or command quoting is fragile. Specify runtime, parameters, exit behavior and expected output. Prefer argument arrays/files/stdin over shell-built command strings, and bounded operations over silent hangs. Never add scripts that are not actually run and checked during development.

Assets belong in output; references belong in reasoning. Do not copy entire manuals, create unused sample folders, add a README duplicating the skill, or depend on tools that do not exist in the target environment. Verify current niche/version-specific facts with primary documentation or the actual tool.

## Audit rubric

Assess these as pass / partial / fail with concrete evidence, rather than an invented numeric quality score:

- **Selection:** realistic intended requests match; nearby unrelated requests do not.
- **Task value:** instructions improve a specific decision, artifact or workflow.
- **Correctness:** commands, paths, version claims and output contracts are verified.
- **Execution:** helper errors, timeouts, quoting and retries behave predictably.
- **Scope:** permissions come from the user; the skill does not invent authority or expand the task.
- **Context cost:** the agent loads the relevant detail without repetitive generic rules.
- **Completion:** observable results establish success and material limitations are reported.

Prioritize demonstrated blockers before cosmetic improvements. For an existing skill, inspect callers before changing filenames, parameters or command behavior. Preserve compatible entrypoints where practical, and disclose intentional compatibility changes. Remove unsupported certainty before adding more instruction text.
