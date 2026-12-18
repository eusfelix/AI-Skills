---
name: skill-creator
description: Create, audit, improve, test and package OpenCode agent skills. Use when the user asks for a new SKILL.md, reusable agent workflow, skill repair or a skill review. Ordinary work performed with an existing skill does not require this authoring workflow.
---

# Skill Creator for Agent Skills clients

## Safe mode for sensitive decisions

Apply `safe-mode` alongside this skill. Verify the exact target, effect and scope of sensitive operations, reuse existing authorization, and continue independent read-only work when approval is missing.

Build skills that measurably improve the agent's decisions and output. Optimize for correct activation, useful instructions, working resources and verified behavior. Longer prompts and more rules are not evidence of quality.

## Required expert team

For every top-level invocation, use a skill/workflow architect and an independent behavioral-evaluation/resource verifier, with the primary agent as manager and sole executor. Read and follow [references/expert-team.md](references/expert-team.md) before planning the work. Reuse one team across related skills and follow-ups; an assigned child reviewer must not recursively spawn a team. Disclose unavailable delegation rather than claiming an independent review.

## Understand the task and installation scope

Inspect the relevant existing skill and its scripts before editing. Identify the intended outcome, representative requests, failure modes and actual runtime/tools. Reuse information already given; ask only for missing facts that materially change implementation. Preserve the user's language, product choice, authorization and constraints.

Choose the requested location. For OpenCode-only global installation use `~/.config/opencode/skills/NAME/`; for a repository use `.opencode/skills/NAME/`; use shared `.agents/skills/` only when shared discovery is wanted. Inspect other discoverable locations for an existing name before creating a duplicate. Never overwrite a bundled skill owned by another application merely because its name matches. See [references/opencode.md](references/opencode.md) when installation or discovery is involved.

## Create or revise

For a new skill, work in a staging directory and initialize only the resources it needs:

```powershell
python "<skill_dir>/scripts/init_skill.py" report-builder --path 'C:/path/to/work/skills' --description 'Create recurring project reports from supplied metrics and notes.' --resources references
```

The initializer creates a scaffold with the required expert-team reference; complete the role assignments and workflow before installation. It refuses an existing destination. For an existing skill, preserve a recoverable copy outside its discovery tree and edit in place or in a staging copy. Do not reinitialize it or discard supported metadata, dependencies or invocation preferences.

Every newly authored custom skill must include the sensitive-decision gate, reuse `safe-mode` and carry the current expert-team contract. Do not weaken the user’s approval preference when optimizing autonomy or reducing prompt length.

Write `description` as a concise selection rule: capability, likely user intent and a meaningful boundary. Put operating details in the body. Include only guidance that changes a capable agent's choices: specific context, non-obvious mechanics, real constraints, decision points, recovery and observable completion. Keep the entrypoint short enough for the task; move conditional detail into linked references and load those only when relevant.

Read [references/authoring.md](references/authoring.md) for writing choices and the audit rubric. Use scripts for repeated deterministic work; use references for conditional knowledge and assets for output materials. Do not add folders, examples, documentation or dependencies without a concrete use.

## Verify behavior, then structure

For a meaningful change, choose representative scenarios before judging the result: a normal request, a nearby request that should not trigger the skill and a relevant failure or ambiguity. Add scenarios in proportion to complexity and risk. Test changed helpers in an isolated workspace, using fixtures or mocks for external services. Read [references/evaluation.md](references/evaluation.md) for the evaluation method.

Use the required independent evaluator on representative requests, giving it the request and skill without the intended answer. The workflow architect and evaluator are actual delegated children whenever the runtime permits; use the disclosed fallback in the team contract if delegation is unavailable. Do not run live deployments, purchases, messages, router changes or other external effects merely to test a skill. Use existing authorization for the actual requested work; do not invent extra confirmation steps for routine local edits.

Run the bundled validator on the finished directory:

```powershell
python "<skill_dir>/scripts/validate_skill.py" 'C:/path/to/work/skills/report-builder' --json
```

It checks the portable authoring profile: YAML, aligned identity, metadata, inline local links, scaffolds, Python syntax and resource paths. This profile is deliberately stricter than OpenCode v2 runtime discovery. It never executes skill helpers. Errors block packaging; warnings need judgment. Structural validity does not prove correct selection, sound decisions, secure code or successful runtime behavior. Fix demonstrated failures, rerun affected checks and stop when the acceptance criteria are met.

## Deliver and install

Review the final diff, preserve the original when updating, then install only the intended skill directory. Do not change OpenCode's models, permissions, MCP settings or other skills as a side effect. Verify the installed files match the tested files. Check discovery in a new OpenCode session when available; otherwise explicitly say that runtime discovery is unverified.

For a portable archive, validate and package:

```powershell
python "<skill_dir>/scripts/package_skill.py" 'C:/path/to/work/skills/report-builder' --output 'C:/path/to/outputs/report-builder.zip'
```

The packager refuses overwriting an archive, paths outside the skill and linked resources. It excludes runtime caches and version-control files. Report what improved, what was tested, installation location and any material limitation. Keep test artifacts outside the installed skill. Learn from confirmed failures by correcting the relevant rule; do not automatically append every session's history.
