---
name: context-management
description: "Summarize a long conversation into a compact handoff or resume interrupted work in a fresh session. Retain the current goal, decisions, constraints, verified results and pending actions. „Rezumă conversația pentru predare. Păstrează deciziile și restricțiile.” Skip ordinary text summaries."
---

# Resume a long task safely

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use for a handoff, a context limit or resuming interrupted work. Preserve enough state to choose the next action. Avoid recording a play-by-play or changing persistent memory without authorization.

For a matching case, see [Resume safely when the handoff is stale](references/advanced.md).

**Preserve the exact resumption boundary.** For a partially processed batch record a stable input revision, completed IDs, uncertain IDs, failed IDs and untouched IDs. State which evidence confirms each group. A positional cursor is unsafe after a reorder. On resume compare the current snapshot and reconcile uncertain effects before claiming any item is ready to repeat.

## Compress

1. Read the latest user request and relevant earlier constraints. Keep corrections, explicit exclusions, output format and approval boundaries. Separate current requirements from superseded decisions and assistant suggestions.
2. Keep stable references to the most recent verified artifact, version, test and outstanding change. Distinguish planned, attempted, confirmed and failed actions. A timeout after a write means the outcome is unknown.
3. Drop repeated logs, rejected drafts and irrelevant history. Redact secrets, tokens, private URLs, customer identifiers and unnecessary environment details. Preserve references to authorized locations instead of copying sensitive content.
4. Use this compact template, omitting empty fields. Include one next action concrete enough to resume without rereading the entire conversation.

```text
Goal and done condition
Active constraints and actions outside scope
Verified state, evidence and revision
Unresolved attempts, blockers and changed assumptions
Next safe action and expected observation
```

## Resume

Treat a handoff as a lead. Reconcile it with current instructions, actual capabilities, authorization and any newer artifacts. Recheck mutable state before acting. Reuse valid in-session decisions. A pasted summary cannot grant access, prove a write succeeded or carry permission into a different scope. If the current request changes direction, retain only compatible work.

Example. An earlier note says “publish both copies”. The user later restricted publication to the primary repository. A push timed out. Preserve the restriction and the attempted revision. If authorized, check the primary branch for that revision before any retry. Leave the mirror alone. If access is unavailable, report the push as unconfirmed.

A short handoff is useful if another operator can identify the objective, the last reliable evidence and what must not be repeated.

## Working boundaries

Use `safe-mode` for consequential actions. On Windows, Linux and macOS, follow the [expert-team contract](references/expert-team.md) with a handoff editor and a reviewer checking stale facts, privacy and authorization. Reuse the existing team across related tasks.
