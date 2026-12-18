# AI Skills 🤖

**A portable toolkit for agents that need to get real work done.**

Research, troubleshoot, write code, manage infrastructure, analyze evidence and build new skills with OpenCode, Claude Code, Codex or any compatible [Agent Skills](https://agentskills.io/) client. One collection, shared workflows, versioned updates from GitHub.

> The AI apocalypse is approaching. Just kidding. Or are we? 👀
>
> In the meantime, let's teach our agents to check the logs, verify their assumptions and keep a recovery plan handy.

### 🚀 Get started in seconds

Choose your agent, copy its installation prompt, and let it configure the catalog:

| Agent | Installation | Updates |
| --- | --- | --- |
| **OpenCode** | [Copy setup prompt](#opencode-setup-on-a-new-machine) | Versioned HTTP catalog |
| **Claude Code** | [Copy setup prompt](#claude-code-setup-on-a-new-machine) | Git marketplace with auto-update enabled |
| **Codex / ChatGPT desktop** | [Copy setup prompt](#codex-setup-on-a-new-machine) | Git marketplace with native refresh |

[Browse skills](#skills) · [Choose an operating mode](#choose-safe-mode-or-automatic-mode) · [Build and validate](#build-and-validate) · [Contribute](#maintenance)

The canonical skill source is `skills/<id>/SKILL.md`. Each workflow is independent of the inference model and gateway.

## Skills

Pick the closest match. For a smaller model, name the skill, the target, what it may change and the evidence you expect.

### Shared across the entire catalog

| Skill | When to use |
| --- | --- |
| [safe-mode](skills/safe-mode/SKILL.md) | Apply the session choice to consequential actions in **every** domain, from publishing Git changes to restoring backups or issuing refunds |
| [romanian-language](skills/romanian-language/SKILL.md) | Write naturally in Romanian, adapt tone, restore diacritics or polish technical and business messages |

Ordinary explanations, calculations and drafting can proceed directly. Before a consequential action, reuse the user's existing choice or ask once. Changing skills or operating systems does not change modes. The [neutral catalog](catalog.json) declares `safe-mode` as a dependency for every other skill. Clients vary in how they load instructions. This is agent guidance, not an operating-system permission control.

### Build, design and ship

| Skill | When to use |
| --- | --- |
| [web-design](skills/web-design/SKILL.md) | Build a responsive interface and test keyboard, mobile and error states |
| [software-engineering](skills/software-engineering/SKILL.md) | Implement and verify repository changes without breaking existing contracts |
| [git-forgejo](skills/git-forgejo/SKILL.md) | Resolve branch conflicts, review releases and verify push mirrors by commit |
| [forgejo-actions](skills/forgejo-actions/SKILL.md) | Debug Linux runner labels, job containers, Python setup and artifacts |
| [ai-gateway](skills/ai-gateway/SKILL.md) | Trace model aliases, client access, streaming and tool calls |
| [skill-creator](skills/skill-creator/SKILL.md) | Author portable skills and test how agents select and use them |

### Operate servers and recover data

| Skill | When to use |
| --- | --- |
| [ansible](skills/ansible/SKILL.md) | Configure Linux groups with inventories, handlers and staged playbooks |
| [server-management](skills/server-management/SKILL.md) | Plan maintenance windows, capacity and rolling updates across hosts |
| [linux-sysadmin](skills/linux-sysadmin/SKILL.md) | Check a service, packages and disk space on one Linux machine |
| [linux](skills/linux/SKILL.md) | Investigate boot failures, kernel behavior, cgroups, I/O and storage recovery |
| [docker-compose](skills/docker-compose/SKILL.md) | Trace service discovery, health checks, volumes and image upgrades |
| [web-hosting](skills/web-hosting/SKILL.md) | Diagnose TLS, virtual hosts, PHP-FPM, reverse proxies and 502 errors |
| [proxmox](skills/proxmox/SKILL.md) | Operate Proxmox VE guests, storage and backup services |
| [database-operations](skills/database-operations/SKILL.md) | Investigate slow SQL, locks, replication lag and production migrations |
| [backup-recovery](skills/backup-recovery/SKILL.md) | Choose a clean restore point and prove recovery in isolation |

### Connect, diagnose and protect

| Skill | When to use |
| --- | --- |
| [network-engineering](skills/network-engineering/SKILL.md) | Design routing, VLANs, addressing and failover. Check overlapping prefixes |
| [network-diagnostics](skills/network-diagnostics/SKILL.md) | Trace a failing connection across DNS, TCP, TLS and application layers |
| [mikrotik](skills/mikrotik/SKILL.md) | Diagnose RouterOS and verify access after changes |
| [cve-research](skills/cve-research/SKILL.md) | Check published CVEs against vendor builds, explain impact and prioritize fixes using [official sources](skills/cve-research/references/sources.md) |
| [cybersecurity](skills/cybersecurity/SKILL.md) | Triage suspected incidents and assess defensive controls |
| [troubleshooting](skills/troubleshooting/SKILL.md) | Isolate a failure when the responsible component is still unknown |

### Run a business

| Skill | When to use |
| --- | --- |
| [business-strategy](skills/business-strategy/SKILL.md) | Choose a segment, price a service and test the offer |
| [business-analysis](skills/business-analysis/SKILL.md) | Compare offers and calculate break-even against real capacity |
| [business-management](skills/business-management/SKILL.md) | Plan staffing, handoffs and measurable improvements to daily operations |
| [billing-automation](skills/billing-automation/SKILL.md) | Reconcile invoices, payments and duplicate subscription events |

### Research and tools

| Skill | When to use |
| --- | --- |
| [deep-research](skills/deep-research/SKILL.md) | Verify claims and resolve contradictory evidence |
| [mathematics](skills/mathematics/SKILL.md) | Check proofs, derivations, assumptions and boundary cases |
| [knowledge-catalog-discovery](skills/knowledge-catalog-discovery/SKILL.md) | Find Google Cloud catalog entries and inspect metadata |
| [openterminal](skills/openterminal/SKILL.md) | Run a bounded job in a disposable local Docker environment |

### Windows, Linux and macOS

Use the same catalog from all three systems. Identify the workstation, the actual execution environment and the target before choosing a command. Replace paths with quoted native paths. Keep JSON, YAML and scripts in UTF-8. Launch helpers with their interpreter so downloaded files need no executable bit.

| Task | Windows | Linux | macOS |
| --- | --- | --- | --- |
| Documentation, reasoning and Romanian writing | Any compatible client | Any compatible client | Any compatible client |
| Python helpers | `py -3` or `python` | `python3` | `python3` |
| MikroTik SSH | Node 22+ and OpenSSH, optional PowerShell adapter | Node 22+ and OpenSSH | Node 22+ and OpenSSH |
| Cloud catalog | Node 22+ and npm | Node 22+ and npx | Node 22+ and npx |
| Ansible controller | WSL, execution image or remote Linux controller | Compatible Python and Ansible | Compatible Python and Ansible |
| OpenTerminal | Local Docker Linux engine | Local Docker Linux engine | Local Docker Linux engine |
| Linux, RouterOS or Proxmox administration | Approved remote connection | Local on the actual target or approved remote connection | Approved remote connection |

The Forgejo job exercises Linux. Use the same offline tests on Windows and macOS when available. The offline suite checks transport arguments and packaging. Test a real router and each native OS separately before claiming live compatibility.

### Try a concrete task

**Limba română** · [Exemple de stil și corectură](skills/romanian-language/references/exemple.md)

```text
Folosește romanian-language. Rescrie pentru un client, pe un ton politicos,
fără să promiți un termen și păstrând codul exact. „A picat deploy-ul cu
E_TIMEOUT. Merge încă versiunea veche. Nu știm de ce.”
```

**CVE research** · [Official sources and direct links](skills/cve-research/references/sources.md)

```text
Use cve-research. Check the published advisory against the supplied inventory.
Start with CVE.org and the product vendor. Separate affected, fixed and unknown
builds. Explain impact, exploitation evidence and the next verification step.
Cite dated sources. Do not upload my inventory or connect to my machines.
```

**Ansible** · [Three-host local lab](skills/ansible/references/operations.md)

```text
Use ansible. Prepare a rolling configuration change for the web group in staging.
Show which hosts the limit selects, how to test one host first and how to prove
a second run changes nothing. Prepare the files only. Do not connect to servers.
```

**Forgejo Actions** · [Runner example](skills/forgejo-actions/references/container.md)

```text
Use forgejo-actions. The linux job fails during Python 3.12 setup in Docker.
Find the project's actual Python requirement and the first failing step.
Propose the smallest workflow patch and a check inside the job container.
```

**Business analysis** · [Offline calculator](skills/business-analysis/scripts/break_even.py)

```text
Use business-analysis. We can deliver 36 plans a month at 85 each.
Variable cost is 69 per plan and monthly fixed cost is 800, all in EUR.
Calculate the shortfall and the price needed to cover costs at capacity.
```

Skills load selectively and supporting files are read only as needed. `safe-mode` provides a shared choice between Safe Mode and Automatic Mode. The collection is model-independent and contains no credentials or tool pre-approvals. Select the specialist matching the task and reuse a single expert team across related skills. When installing, check for an existing `safe-mode` ID and preserve the user's existing permission choices.

## Client configuration

For project installation, copy the corresponding generated skill directories into a project's `.opencode/skills`, `.claude/skills`, or `.agents/skills`. The `dist` tree is generated locally by the build. For global use, place skill directories under `~/.config/opencode/skills`, `~/.claude/skills` or `~/.agents/skills` respectively, after checking for existing IDs. OpenCode and Codex both discover `~/.agents/skills`, so a single shared copy can serve both.

When installing a subset or registering individual skills in a central catalog, include `safe-mode` alongside the selected domain skills.

### Choose Safe Mode or Automatic Mode

For the first consequential operation in a session, the shared skill asks which mode the user prefers unless the preference is already clear. Say **`nu vreau safe mode`** or **`automatic mode`** to skip the additional Safe Mode approval workflow in that session. Say **`activează safe mode`** or **`enable safe mode`** to restore it. The selected mode applies across domain skills, and the client’s actual permissions and explicit user constraints remain in force.

OpenCode also reads explicit local sources or HTTP catalogs from its `skills` configuration array. A repository clone can be referenced by an absolute path to its `skills` directory. A published HTTP catalog must expose `skills/index.json` and the referenced files under the same base URL. A Git SSH URL is a Git remote and cannot be substituted for an HTTP catalog endpoint.

When appropriate, invoke a skill explicitly with `@deep-research` in OpenCode or `$deep-research` in Codex. Claude Code plugin skills use namespaced commands such as `/ai-skills:deep-research`. Automatic selection depends on the client and configured model.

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

### Claude Code setup on a new machine

**Copy and paste this prompt into Claude Code** to install the GitHub marketplace at user scope:

```text
Configure Claude Code to use the AI-Skills marketplace from:

https://github.com/eusfelix/AI-Skills

1. Detect the installed Claude Code version and supported plugin commands.
   Inspect existing marketplaces and plugins to avoid duplicate installation.
2. Register the GitHub repository as a marketplace and install the ai-skills
   plugin at user scope, using the supported CLI or interactive commands:
   claude plugin marketplace add eusfelix/AI-Skills
   claude plugin install ai-skills@ai-skills --scope user
3. Enable native auto-update for the ai-skills marketplace. In an interactive
   Claude Code session, open /plugin, go to Marketplaces, select ai-skills,
   and turn on auto-update. Use a documented equivalent if your version has one.
   Verify the setting, since third-party marketplaces are usually off by default.
4. Check for any pending update and load the plugin in a new session or use
   /reload-plugins when supported. Preserve other marketplaces, plugins, and
   permission settings.
5. Verify the installed ai-skills plugin and its skill IDs against the current
   GitHub skills/index.json. Report the plugin version, auto-update status,
   how updates become active, and any remaining blockers.

Complete the setup and verification on this machine.
```

Claude Code's marketplace auto-update refreshes installed plugin files after session startup. A new session or `/reload-plugins` loads the updated version. Enable it specifically for AI-Skills in the marketplace settings. For a manual refresh, use `claude plugin update ai-skills@ai-skills`. See [Claude Code plugin updates](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated).

### Codex setup on a new machine

**Copy and paste this prompt into Codex CLI or Codex in the ChatGPT desktop app** to track the GitHub marketplace and install its shared plugin:

```text
Configure this Codex installation to use the AI-Skills marketplace from:

https://github.com/eusfelix/AI-Skills.git

1. Detect the installed Codex version and supported plugin commands. Inspect
   existing marketplaces and installed plugins, preserving unrelated settings.
2. Register the Git marketplace on the main branch and install its ai-skills
   plugin with the native commands when supported:
   codex plugin marketplace add eusfelix/AI-Skills --ref main
   codex plugin add ai-skills@ai-skills
   If this surface installs through the Plugins Directory instead, select the
   AI Skills marketplace and install its ai-skills plugin there.
3. Enable native marketplace auto-update if the installed version supports it.
   Use the documented option or marketplace settings for ai-skills only.
   In versions that support the marketplace auto_update configuration field,
   set it to true in the existing [marketplaces.ai-skills] table.
   Retain the Git source and main branch so future versions can be fetched.
4. Verify the native update mechanism and its trigger. Refresh this marketplace
   when needed with: codex plugin marketplace upgrade ai-skills
   If the user needs periodic refresh beyond the native mechanism, configure
   an OS-appropriate scheduled job for this marketplace and verify its result.
5. Confirm the installed plugin is enabled and compare its available skills
   against the GitHub skills/index.json. Check in a new session if necessary.
   Report the marketplace source, plugin version, skill count, automatic update
   setting, refresh behavior, and any remaining blockers.

Complete the setup and verification on this machine.
```

Codex tracks the Git repository as a configured marketplace. Native refresh behavior varies by client version. Current source supports a marketplace-specific `auto_update` option that checks for Git plugin updates when plugins are listed. The explicit `codex plugin marketplace upgrade ai-skills` command provides a refresh path. See [marketplace commands](https://learn.chatgpt.com/docs/developer-commands#codex-plugin-marketplace) and the [Codex configuration schema](https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json).

## Git catalogs

Forgejo is the authoritative development repository. Its automatic push mirror publishes the `main` branch to [GitHub](https://github.com/eusfelix/AI-Skills) on commits and at 15-minute intervals. Make repository changes in Forgejo so both catalogs stay synchronized. Claude Code can register its Git marketplace directly, and Codex supports a Git-backed marketplace using the same repository. Both marketplaces reference the shared bundle at the repository root, which contains all source skills. The neutral `catalog.json` can be used by other agent clients or a future adapter.

Clients can register the generated catalog or a periodically updated Git checkout. The catalog files are prepared and maintained automatically, independently of any running inference gateway.

## Build and validate

The repository runner uses Python 3.10+, PyYAML and Node.js 22+ for the JavaScript tests. Use the installed Python launcher from the platform table. No network is needed for the build after the dependency is available.

```sh
python -m pip install -r requirements.txt
python scripts/catalog.py build
python scripts/catalog.py check
python -B -m unittest discover -s tests
node --test tests/portable.test.js
```

The runner validates source files, generates native catalogs and plugin manifests in Git, and builds deterministic distribution packages in `dist/`. It outputs equivalent source directories for each client and one ZIP per skill. The offline tests compare the packaged bytes with the sources, check README and scenario coverage, and exercise the break-even and network helpers. Use the [small-model trials](evaluation/scenarios.md#small-model-trials) to evaluate agent behavior separately.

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
