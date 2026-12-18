# AI Skills

Portable, task-specific skills for OpenCode, Claude Code, Codex and other clients implementing the [Agent Skills standard](https://agentskills.io/). The canonical source is `skills/<id>/SKILL.md`. Keep the instructions independent of the inference model and gateway.

## Skills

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
| [brave-browser](skills/brave-browser/SKILL.md) | Authorized local Brave browser automation |
| [knowledge-catalog-discovery](skills/knowledge-catalog-discovery/SKILL.md) | Google Cloud knowledge catalog discovery |
| [linux](skills/linux/SKILL.md) | Practical Linux administration and operational workflows |
| [mikrotik](skills/mikrotik/SKILL.md) | RouterOS diagnostics and safe configuration |
| [network-diagnostics](skills/network-diagnostics/SKILL.md) | Layered network troubleshooting |
| [openterminal](skills/openterminal/SKILL.md) | Disposable Docker-based Linux execution |
| [proxmox](skills/proxmox/SKILL.md) | Proxmox VE and backup service operations |
| [skill-creator](skills/skill-creator/SKILL.md) | Authoring, validating and packaging reusable skills |
| [safe-mode](skills/safe-mode/SKILL.md) | Authorization, impact, safe execution and recovery for consequential actions |

The set has no tool pre-approvals, secrets, organization-specific facts, or required model names. Skills load selectively and supporting files are read only as needed. `safe-mode` is included as a shared safety workflow for the domain skills. Select the specialist matching the task and reuse a single expert team across related skills. When installing, check for an existing `safe-mode` ID and preserve the user's existing permission choices.

## Build and validate

Python 3.10+ and PyYAML are required for the repository runner. No network is needed for the build after the dependency is available.

```sh
python -m pip install -r requirements.txt
python scripts/catalog.py build
python scripts/catalog.py check
```

The runner validates source files, generates native catalogs and plugin manifests in Git, and builds deterministic distribution packages in `dist/`. It outputs equivalent source directories for each client and one ZIP per skill for supported skill upload interfaces.

| Output | Purpose |
| --- | --- |
| `skills/index.json` | OpenCode HTTP catalog, hosted beside skill directories |
| `catalog.json` | Client-neutral catalog with descriptions, versions, source paths and dependencies |
| `.claude-plugin/marketplace.json` | Claude Code Git marketplace |
| `.agents/plugins/marketplace.json` | Codex/ChatGPT desktop Git marketplace |
| `plugin.json` and `.claude-plugin/plugin.json` | Portable Agent Plugins manifest and Claude Code compatibility manifest for the shared bundle |
| `dist/opencode/.opencode/skills/` | OpenCode project or global installation source |
| `dist/claude/.claude/skills/` | Claude Code project or global installation source |
| `dist/codex/.agents/skills/` | Codex project or global installation source |
| `dist/archives/<id>.zip` | Portable individual skill archive, with the required top-level skill directory |

The catalog version for each skill is derived from its content, including supporting files. Updating a skill changes its catalog version and increments the shared plugin's patch version. Forgejo Actions builds and checks catalogs on each push or pull request. On `main`, the workflow commits changed generated JSON manifests back to the same repository using the automatic repository-scoped token. Pull requests generate and validate files without publishing them. The runner uses the `linux` label and a Node/Debian job container with system Python, avoiding platform-specific Python tool-cache downloads.

## Client configuration

For project installation, copy the corresponding generated skill directories into a project's `.opencode/skills`, `.claude/skills`, or `.agents/skills`. The `dist` tree is generated locally by the build. For global use, place skill directories under `~/.config/opencode/skills`, `~/.claude/skills` or `~/.agents/skills` respectively, after checking for existing IDs. OpenCode and Codex both discover `~/.agents/skills`, so a single shared copy can serve both.

When installing a subset or registering individual skills in a central catalog, include `safe-mode` alongside the selected domain skills.

### Choose Safe Mode or Automatic Mode

For the first consequential operation in a session, the shared skill asks which mode the user prefers unless the preference is already clear. Say **`nu vreau safe mode`** or **`automatic mode`** to skip the additional Safe Mode approval workflow in that session. Say **`activează safe mode`** or **`enable safe mode`** to restore it. The selected mode applies across domain skills, and the client’s actual permissions and explicit user constraints remain in force.

OpenCode also reads explicit local sources or HTTP catalogs from its `skills` configuration array. A repository clone can be referenced by an absolute path to its `skills` directory. A published HTTP catalog must expose `skills/index.json` and the referenced files under the same base URL. A Git SSH URL is a Git remote and cannot be substituted for an HTTP catalog endpoint.

Invoke explicitly when appropriate: OpenCode `@deep-research`, Claude Code `/deep-research`, Codex `$deep-research` in supported interfaces. Automatic selection depends on the client and configured model.

### OpenCode setup on a new machine

**Copy and paste this prompt into OpenCode** to configure the public catalog globally on Windows, Linux or macOS:

```text
Configure this OpenCode installation to use the public AI-Skills catalog:

https://raw.githubusercontent.com/eusfelix/AI-Skills/main/skills/

1. Detect the installed OpenCode version and confirm support for HTTP skills catalogs.
2. Locate and back up the existing global OpenCode configuration. Add the URL to the
   existing skills array, preserving other entries and all unrelated settings.
3. Check that the catalog index is reachable, and reload OpenCode configuration using
   the supported command if needed. Avoid duplicate AI-Skills sources.
4. Use the native HTTP catalog version-refresh mechanism. Determine when the
   installed version reloads HTTP catalogs, and explain whether it checks for
   updates while running. If the user explicitly wants periodic updates beyond
   the native mechanism, configure an OS-appropriate check every 15 minutes and
   reload configuration only after the catalog changes.
5. Verify the actual skill IDs against the current catalog index and confirm they
   come from the HTTP catalog. Verify a periodic job only if one was requested.
6. Report the configuration location, verified skill count, update mechanism,
   and any remaining blockers.

Complete the setup and verification on this machine.
```

OpenCode v2 accepts the following entry in its global configuration. Merge it into the existing configuration:

```json
{
  "skills": ["https://raw.githubusercontent.com/eusfelix/AI-Skills/main/skills/"]
}
```

The [catalog index](https://raw.githubusercontent.com/eusfelix/AI-Skills/main/skills/index.json) can be opened in a browser to verify availability. GitHub Raw serves individual files, so browsing the base directory itself returns HTTP 404. OpenCode uses that base URL to retrieve the index and the listed skill files. The generated index changes skill versions when their contents change, which enables OpenCode to refresh its native cache when the catalog is loaded. Continuous periodic HTTP polling is version-dependent; OpenCode maintainers documented load-time HTTP fetching in [issue #37426](https://github.com/anomalyco/opencode/issues/37426). Use the native configuration first. An optional periodic check can help when a service runs continuously and requires fresh skills without a manual configuration reload.

## Git catalogs

Forgejo is the authoritative development repository. Its automatic push mirror publishes the `main` branch to [GitHub](https://github.com/eusfelix/AI-Skills) on commits and at 15-minute intervals. Make repository changes in Forgejo so both catalogs stay synchronized. Claude Code can register its Git marketplace directly, and Codex supports a Git-backed marketplace using the same repository. Both marketplaces reference the shared bundle at the repository root, which contains all source skills. The neutral `catalog.json` can be used by other agent clients or a future adapter.

Clients can register the generated catalog or a periodically updated Git checkout. The catalog files are prepared and maintained automatically, independently of any running inference gateway.

## Maintenance

1. Edit the canonical `SKILL.md` and supporting files for one skill. Keep the description specific and concise, with activation boundaries.
2. Verify representative prompts, neighboring nonmatches and failure cases in [evaluation/scenarios.md](evaluation/scenarios.md).
3. Generate and review the catalogs locally when possible, and inspect the change before merging. CI refreshes generated manifests on `main`. Never add personal information, credentials, internal hostnames, or permission grants to a shared skill.

## References

- [Agent Skills specification](https://agentskills.io/specification)
- [OpenCode skills and HTTP catalogs](https://dev.opencode.ai/docs/skills/)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Codex skills](https://learn.chatgpt.com/docs/build-skills)
- [Claude Code Git marketplaces](https://code.claude.com/docs/en/plugins/create-marketplace)
- [OpenAI plugin and Git marketplace packaging](https://developers.openai.com/plugins/build/plugins)
- [Forgejo Actions reference](https://forgejo.org/docs/latest/user/actions/reference/)
