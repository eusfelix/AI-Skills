# Authoring and audit decisions

## Design from requests

Before writing, capture the intended outcome and a few representative requests. Identify which facts a general agent would not know: a local schema, an API contract, a fragile command sequence, an output template or a domain-specific failure. Those facts are the skill's value. Generic advice such as “be accurate” adds little unless tied to a concrete verification method.

Frontmatter is selection metadata. Prefer “Find and inspect Google Cloud catalog entries and metadata” to “Expert assistant for all data tasks.” Keep enough boundaries to prevent a likely collision with another skill, without exhaustive exclusions. A good skill may activate implicitly when relevant; explicit-only invocation is a user preference, not a substitute for authorization at the point of an external action.

## Write for discovery

- Draft two requests using the user's own vocabulary. Include a symptom or goal that makes sense before anyone has identified the product. Keep exact error codes and useful acronyms.
- Open with the discriminating action. “Trace a delayed message through SMTP queues” and “Rewrite an email for a customer” both involve mail. The verb and outcome separate them.
- Use one short natural example for another supported language. Avoid translating the entire description or listing spelling variants. Keep commands, permissions and lengthy procedures inside the skill.
- Distinguish handoff from collaboration. “For a failed build use the CI skill” redirects the task. “Pair with the CI skill to test this release” makes sense only if both tasks were requested. Check that named neighbors exist in the target catalog.
- Treat 250–500 characters as a writing target for this bilingual collection. Follow the destination's metadata limits. Preserve short descriptions elsewhere when they already route well.

## Serve users in any language

Write the skill in English. The agent uses it for requests in English, Romanian or any other language and replies in the language of the user. Do not create a second translated skill, because both copies would compete for selection and drift apart.

- Include a natural English trigger and a short Romanian example in the description. Test both in the selection fixtures. Other languages rely on the model matching the meaning.
- Keep the shared **Language** paragraph from the initializer at the top of the body.
- For a skill that logs in to a system, pass `--access` to the initializer. It adds the shared **Saved access** paragraph and its [reference](saved-access.md), so the agent checks the vault and memory before asking.
- Give fixed user-facing wording in English, with a Romanian version when the exact phrase matters. Tell the agent to translate it for other languages.
- Keep helper output and errors in English. The agent explains them in the language of the user.

## Choose the right instruction strength

| Situation | Instruction style |
|---|---|
| Several sound approaches exist | Outcome, tradeoffs and selection criteria |
| Preferred, repeatable workflow | Short sequence with adaptable parameters |
| Wrong order can cause lockout/data loss | Exact preconditions, protection, validation and recovery |
| Commands differ by version or environment | Detect relevant facts first; route to supported variants |

Avoid universal procedures derived from one incident. Label verified environment facts with the date/version and recheck facts that may change. Preserve real operational invariants when shortening an existing skill. A one-line “use best practices” is not a replacement for a needed recovery procedure.

## Structure for selective reading

Keep shared purpose, mode selection and essential rules in `SKILL.md`. Link a reference where it becomes relevant and say when to load it. Keep large schemas, uncommon operations and platform-specific examples in references. In this catalog, include the expert-team reference even in a short entrypoint. The initializer bundles it automatically. Assign concrete specialties and honor its non-recursive child-reviewer branch.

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
