# OpenCode integration

This installation was checked with OpenCode **v2.0.29** on 2026-10-15. Use the [official v2 Skills documentation](https://dev.opencode.ai/v2/docs/skills/) for this version, not the v1 instructions. Recheck version and documentation when changing discovery or invocation behavior.

## Locations and identity

| Scope | Directory |
|---|---|
| Shared global (user-selected here) | `~/.agents/skills/NAME/SKILL.md` |
| OpenCode global | `~/.config/opencode/skills/NAME/SKILL.md` |
| OpenCode project | `.opencode/skills/NAME/SKILL.md` |
| Shared project | `.agents/skills/NAME/SKILL.md` |
| Claude-compatible | `~/.claude/skills/NAME/SKILL.md` or `.claude/skills/NAME/SKILL.md` |

Both global locations are valid. Use the user's requested scope; keep one authoritative copy per ID unless an override is intentional. Project-local discovery walks toward the project root. Explicit `skills` config entries add sources. Later sources override earlier definitions of the same ID: built-ins, Claude-compatible, shared `.agents`, OpenCode global, OpenCode project, then explicit sources.

In v2, a directory skill's **ID comes from its directory**, while `name` is a display label. Root-level `NAME.md` skills are also supported. For a portable directory skill, prefer the exact filename `SKILL.md`, an aligned lowercase kebab-case name of 1..64 characters and a meaningful description of at most 1024 characters. These are the bundled validator's authoring rules, not mandatory v2 runtime limits. V2 accepts optional frontmatter and does not enforce those name/length limits; a skill without a description is not advertised to the model.

## Invocation in v2

Mention **`@skill-creator`** in a user prompt. The model loads it through the skill tool using `{"id":"skill-creator"}`. Do not use the v1 `{"name": ...}` tool input for v2.

To keep a skill discoverable automatically, leave invocation-disabling fields unset. Only when the user requests manual-only selection, use metadata `opencode/autoinvoke: "false"` or native `disable-model-invocation: true`. If both exist, `opencode/autoinvoke` takes precedence. Metadata values as strings are portable; the native top-level field is a YAML boolean.

V1's `opencode/slash: "true"` does **not** register a v2 slash command. The initializer's optional `--slash` flag is retained for v1 compatibility only. Do not promise `/skill-creator` on v2 or create a separate command unless the user wants one. OpenAI's `agents/openai.yaml` is not an OpenCode registration file.

## Verify actual discovery

On v2, the CLI can inspect the active server without sending a model prompt:

```powershell
opencode --version
opencode debug paths
opencode api GET /api/skill
```

The skill list includes `id`, `path`, description and content for the selected location. Check the expected ID and exact installed path; file existence alone is insufficient. Inspect only the relevant entry instead of dumping all skill contents. If route names differ, inspect the running server's OpenAPI schema and filter to skill routes.

If discovery fails, check location, path-derived ID, description, invocation fields, skill permissions and later overriding sources. Do not change permissions to force discovery. Configuration reload may cancel pending permission/form requests, so first prefer file watching or inspection in a fresh location/session. Verify reload effects before choosing a broader reload on an active server.

If only local validation was possible, say runtime discovery is unverified. Never equate a valid archive with a loaded skill. Existing conversations may retain already-loaded instructions.

## Tool runtime

The bundled authoring tools use Python 3.10+ and PyYAML. Check `python -c "import yaml"` if needed. If the dependency is missing, report it and use an existing environment or manual inspection; do not install packages into unrelated projects. Helpers do not install skills, change configuration/permissions or contact external services.
