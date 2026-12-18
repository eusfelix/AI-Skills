# AI Skills

Portable, task-specific skills for OpenCode, Claude Code, Codex and other clients implementing the [Agent Skills standard](https://agentskills.io/). The canonical source is `skills/<id>/SKILL.md`. Keep the instructions independent of the inference model and gateway.

## First release

| Skill | When to use |
| --- | --- |
| [deep-research](skills/deep-research/SKILL.md) | Evidence-based research and conflicting sources |
| [software-engineering](skills/software-engineering/SKILL.md) | Implementing, reviewing and verifying repository changes |
| [linux-sysadmin](skills/linux-sysadmin/SKILL.md) | Linux administration and service diagnosis |
| [network-engineering](skills/network-engineering/SKILL.md) | IP networking, routing, VLANs and connectivity |
| [cybersecurity](skills/cybersecurity/SKILL.md) | Authorized defensive security and incident triage |
| [troubleshooting](skills/troubleshooting/SKILL.md) | Cross-component diagnosis and recovery |
| [business-analysis](skills/business-analysis/SKILL.md) | Decision analysis, metrics and economic trade-offs |
| [mathematics](skills/mathematics/SKILL.md) | Proofs, derivations and substantive quantitative reasoning |
| [safe-mode](skills/safe-mode/SKILL.md) | Authorization, impact, safe execution and recovery for consequential actions |

The set has no tool pre-approvals, secrets, organization-specific facts, or required model names. Skills load selectively and supporting files are read only as needed. `safe-mode` is included as a shared safety workflow for the domain skills. If a client already supplies a more specialized Linux or networking skill, prefer the existing specialist. When installing, check for an existing `safe-mode` ID and preserve the user's existing permission choices.

## Build and validate

Python 3.10+ and PyYAML are required for the repository runner. No network is needed for the build after the dependency is available.

```sh
python -m pip install -r requirements.txt
python scripts/catalog.py build
python scripts/catalog.py check
```

The runner validates source files, generates `skills/index.json` for OpenCode HTTP catalogs and builds deterministic distribution packages in `dist/`. It outputs equivalent source directories for each client and one ZIP per skill for supported skill upload interfaces. It does not install them or publish to a network service.

| Output | Purpose |
| --- | --- |
| `skills/index.json` | OpenCode HTTP catalog, hosted beside skill directories |
| `dist/opencode/.opencode/skills/` | OpenCode project or global installation source |
| `dist/claude/.claude/skills/` | Claude Code project or global installation source |
| `dist/codex/.agents/skills/` | Codex project or global installation source |
| `dist/archives/<id>.zip` | Portable individual skill archive, with the required top-level skill directory |

The catalog version for each skill is derived from its approved content, including supporting files. Updating a skill changes its catalog version. CI checks the committed catalog and rebuilds packages without contacting inference models.

## Client configuration

For project installation, copy the corresponding generated skill directories into a project's `.opencode/skills`, `.claude/skills`, or `.agents/skills`. The `dist` tree is generated locally by the build. For global use, place skill directories under `~/.config/opencode/skills`, `~/.claude/skills` or `~/.agents/skills` respectively, after checking for existing IDs. OpenCode and Codex both discover `~/.agents/skills`, so a single shared copy can serve both.

When installing a subset or registering individual skills in a central catalog, include `safe-mode` alongside the selected domain skills.

OpenCode also reads explicit local sources or HTTP catalogs from its `skills` configuration array. A repository clone can be referenced by an absolute path to its `skills` directory. A published HTTP catalog must expose `skills/index.json` and the referenced files under the same base URL. A Git SSH URL is a Git remote and cannot be substituted for an HTTP catalog endpoint.

Invoke explicitly when appropriate: OpenCode `@deep-research`, Claude Code `/deep-research`, Codex `$deep-research` in supported interfaces. Automatic selection depends on the client and configured model.

## LiteLLM integration

LiteLLM can be the administrator-facing registry. The observed installed LiteLLM version (1.92.0) accepts a repository URL, optional subfolder, name, description, category, keywords and version in **Skills > Add Skill**. Published entries appear in its Claude Code marketplace endpoint. Keep Git as content source and let LiteLLM manage availability through that registry.

For each registered entry, use the repository URL accessible to the consumer and the subpath `skills/<id>`. A staged registration should be validated against the repository and a single authorized client before wider publication. The LiteLLM marketplace format is distinct from the OpenCode `index.json` format; a thin adapter is required for OpenCode to mirror LiteLLM's enabled entries automatically. Do not equate the public marketplace with private skill visibility. Use appropriate access control for repository content.

The repository is ready for registration, but LiteLLM has not been linked to it or used for automatic distribution yet.

## Maintenance

1. Edit the canonical `SKILL.md` and supporting files for one skill. Keep the description specific and concise, with activation boundaries.
2. Verify representative prompts, neighboring nonmatches and failure cases in [evaluation/scenarios.md](evaluation/scenarios.md).
3. Generate and review the catalog, run CI, and inspect the change before publishing a version. Never add personal information, credentials, internal hostnames, or permission grants to a shared skill.

## References

- [Agent Skills specification](https://agentskills.io/specification)
- [OpenCode skills and HTTP catalogs](https://dev.opencode.ai/docs/skills/)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Codex skills](https://learn.chatgpt.com/docs/build-skills)
- [LiteLLM skills](https://docs.litellm.ai/docs/skills)
