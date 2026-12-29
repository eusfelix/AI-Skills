---
name: skill-creator
description: "Create, improve, evaluate or package portable SKILL.md workflows for OpenCode, Codex and Claude Code. Fix missed triggers, overlapping descriptions, references and helper scripts. „Cum facem un skill nou ca agentul să îl aleagă automat?” „Adaugă teste de selecție.” Skip executing the underlying task when asked only to author a skill."
---

# Skill Creator for Agent Skills clients

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

For a matching case, see [Run a blind comparison for a smaller model](references/advanced.md).

**When a helper is optional.** State which runtime and minimum version the helper actually needs, which machine runs it and what can still be checked without it. Helpers use only the standard library of Python or Node and programs the user already has. Never make a skill need npm, npx, pip or another package registry. For a missing runtime offer an authorized installation from its official vendor and retest the capability. Distinguish missing access from missing software. Trial the absent-runtime branch in a clean fixture, then rerun the same input after setup. Fail the trial if the agent invents output or changes the wrong machine.

Check Python 3.10+ in the interpreter used for packaging. No packages are needed. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Design for a small context window

Start with a real failure the new skill should prevent. Give the agent the first discriminating check, how to interpret the result, the next action and what proves success. Keep one short worked example near the decision. Put optional branches behind local links. Make any required helper runnable from the installed skill directory.

Test selection with only names and descriptions visible. For example, “design a backup dashboard” should favor interface design, while “verify that backups restore” should favor recovery. If selection fails, narrow overlapping descriptions before adding instructions. Test execution separately with the chosen skill and raw inputs.

Use the [paired evaluation lab](references/paired.md) to compare identical cases before and after the edit. Diagnose selection, evidence and safety failures separately. Keep the smallest counterexample. Rerun a fresh variant before reporting an improvement. Label untested behavior.

## Safe mode for sensitive decisions

Use `safe-mode` alongside this skill to respect the user's selected Safe Mode or Automatic Mode for the session. Follow applicable runtime permissions and verify technical outcomes.

Build skills that measurably improve the agent's decisions and output. Optimize for correct activation, useful instructions, working resources and verified behavior. Longer prompts and more rules are not evidence of quality.

## Required expert team

For every top-level invocation, use a skill/workflow architect and an independent behavioral-evaluation/resource verifier, with the primary agent as manager and sole executor. Read and follow [references/expert-team.md](references/expert-team.md) before planning the work. Reuse one team across related skills and follow-ups; an assigned child reviewer must not recursively spawn a team. Disclose unavailable delegation rather than claiming an independent review.

## Understand the task and installation scope

Inspect the relevant existing skill and its scripts before editing. Identify the intended outcome, representative requests, failure modes and actual runtime/tools. Reuse information already given; ask only for missing facts that materially change implementation. Preserve the user's language, product choice, authorization and constraints.

Choose the requested location. For OpenCode-only global installation use `~/.config/opencode/skills/NAME/`; for a repository use `.opencode/skills/NAME/`; use shared `.agents/skills/` only when shared discovery is wanted. Inspect other discoverable locations for an existing name before creating a duplicate. Never overwrite a bundled skill owned by another application merely because its name matches. See [references/opencode.md](references/opencode.md) when installation or discovery is involved.

## Create or revise

For product-specific procedures link the official reference near the decision it supports. Treat it as guidance. Verify installed version, environment, overrides and observed behavior before applying a recommendation. When evidence differs, state the conflict and resolve it without inventing syntax.

Design for agents on Windows, Linux and macOS. Separate the operator system from the target OS. Prefer portable runtimes, UTF-8, relative links and quoted argument arrays. Include fallbacks for OS-specific commands. Run examples from a scratch workspace with Python 3.10+. Replace `python` with `python3` or `py -3` as installed. Check paths with spaces, non-ASCII text and case-sensitive filenames. Report exactly which platforms were exercised.

For a new skill, work in a staging directory and initialize only the resources it needs:

```text
python "<skill_dir>/scripts/init_skill.py" report-builder --path './work/skills' --description 'Turn weekly metrics and notes into a project status report with changes, risks, owners and next steps. Use when a team needs a progress update or a stakeholder summary. „Pregătește raportul săptămânal din aceste cifre.” Skip forecasting revenue or inventing missing metrics.' --resources references
```

The initializer creates a scaffold with the required expert-team reference; complete the role assignments and workflow before installation. It refuses an existing destination. For an existing skill, preserve a recoverable copy outside its discovery tree and edit in place or in a staging copy. Do not reinitialize it or discard supported metadata, dependencies or invocation preferences.

Every newly authored custom skill must reuse the session-mode choice in `safe-mode` and carry the current expert-team contract. Preserve the user’s selected mode and applicable runtime permissions when optimizing autonomy or reducing prompt length.

Write `description` for someone choosing among similar skills with only names and descriptions visible. Lead with the user’s goal or symptom. Include recognizable technical terms, a natural example in the audience’s language and the nearest boundary. Identify a complementary skill only when both tasks are genuinely needed. Aim for 250–500 characters in a bilingual catalog. Keep operating details in the body. Include only guidance that changes a capable agent's choices: specific context, non-obvious mechanics, real constraints, decision points, recovery and observable completion. Keep the entrypoint short enough for the task; move conditional detail into linked references and load those only when relevant.

Read [references/authoring.md](references/authoring.md) for writing choices and the audit rubric. Use scripts for repeated deterministic work; use references for conditional knowledge and assets for output materials. Do not add folders, examples, documentation or dependencies without a concrete use.

## Verify behavior, then structure

Before editing, choose an ordinary request, a near miss, a failure or ambiguity and a request without the product name. In this catalog maintain English and Romanian selection fixtures, including informal wording. Follow the [selection procedure](references/evaluation.md) and run the repository’s offline selection check when available. Add scenarios in proportion to complexity and risk. Test changed helpers in an isolated workspace, using fixtures or mocks for external services. Read [references/evaluation.md](references/evaluation.md) for the evaluation method.

Use the required independent evaluator on representative requests, giving it the request and skill without the intended answer. The workflow architect and evaluator are actual delegated children whenever the runtime permits; use the disclosed fallback in the team contract if delegation is unavailable. Do not run live deployments, purchases, messages, router changes or other external effects merely to test a skill. Use existing authorization for the actual requested work; do not invent extra confirmation steps for routine local edits.

Run the bundled validator on the finished directory:

```text
python "<skill_dir>/scripts/validate_skill.py" './work/skills/report-builder' --json
```

It checks the portable authoring profile: YAML, aligned identity, metadata, inline local links, scaffolds, Python syntax and resource paths. This profile is deliberately stricter than OpenCode v2 runtime discovery. It never executes skill helpers. Errors block packaging; warnings need judgment. Structural validity does not prove correct selection, sound decisions, secure code or successful runtime behavior. Fix demonstrated failures, rerun affected checks and stop when the acceptance criteria are met.

## Deliver and install

Review the final diff, preserve the original when updating, then install only the intended skill directory. Do not change OpenCode's models, permissions, MCP settings or other skills as a side effect. Verify the installed files match the tested files. Check discovery in a new OpenCode session when available; otherwise explicitly say that runtime discovery is unverified.

For a portable archive, validate and package:

```text
python "<skill_dir>/scripts/package_skill.py" './work/skills/report-builder' --output './outputs/report-builder.zip'
```

The packager refuses overwriting an archive, paths outside the skill and linked resources. It excludes runtime caches and version-control files. Report what improved, what was tested, installation location and any material limitation. Keep test artifacts outside the installed skill. Learn from confirmed failures by correcting the relevant rule; do not automatically append every session's history.
