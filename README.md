# AI Skills 🤖

**A portable toolkit for agents that need to get real work done.**

Research, troubleshoot, write code, manage infrastructure, analyze evidence and build new skills with OpenCode, Claude Code, Codex or any compatible [Agent Skills](https://agentskills.io/) client. One collection, shared workflows, versioned updates from GitHub.

> The AI apocalypse is approaching. Just kidding. Or are we? 👀
>
> In the meantime, let's teach our agents to check the logs, verify their assumptions and keep a recovery plan handy.

### 🚀 Get started in seconds

Choose your client and follow its setup instructions.

| Agent | Installation | Updates |
| --- | --- | --- |
| **OpenCode** | [Copy setup prompt](#opencode-setup-on-a-new-machine) | Versioned HTTP catalog · [Optional reasoning prompt](#optional-opencode-reasoning-and-routing) |
| **Open WebUI** | [Import from URL](#open-webui-import) | Manual reimport |
| **Claude Code** | [Copy setup prompt](#claude-code-setup-on-a-new-machine) | Git marketplace with auto-update enabled |
| **Codex / ChatGPT desktop** | [Copy setup prompt](#codex-setup-on-a-new-machine) | Git marketplace with native refresh |

[Browse skills](#skills) · [Choose an operating mode](#choose-safe-mode-or-automatic-mode) · [Try an example](#try-a-concrete-task) · [Catalog links](#catalog-links)

Select a skill below to read its instructions and see what it can do.

## Skills

Pick the closest match. For a smaller model, name the skill, the target, what it may change and the evidence you expect.

### Shared across the entire catalog

| Skill | When to use |
| --- | --- |
| [safe-mode](skills/safe-mode/SKILL.md) | Apply the session choice to consequential actions in **every** domain, from publishing Git changes to restoring backups or issuing refunds |
| [romanian-language](skills/romanian-language/SKILL.md) | Write naturally in Romanian, translate to or from English, adapt tone, restore diacritics or polish technical and business messages |

Ordinary explanations, calculations and drafting can proceed directly. Before a consequential action, reuse the user's existing choice or ask once. Changing skills or operating systems does not change modes. The [neutral catalog](catalog.json) declares `safe-mode` as a dependency for every other skill. Clients vary in how they load instructions. This is agent guidance, not an operating-system permission control.

### Reason, plan and check your work

Start with the skill for the job. Add one of these helpers when you need its particular check. For a smaller model, pass the verified result to the next skill instead of loading the whole group. Selection depends on your client and model.

| Skill | When to use |
| --- | --- |
| [command-validation](skills/command-validation/SKILL.md) | Check target, privileges, quoting, side effects and recovery before execution. [Compare two plans offline](skills/command-validation/references/lab.md) |
| [error-recovery](skills/error-recovery/SKILL.md) | [Reconcile a partial batch](skills/error-recovery/references/lab.md), interrupt retry loops and resume from verified state |
| [tool-use-discipline](skills/tool-use-discipline/SKILL.md) | Choose a suitable tool and detect [missing or duplicated results](skills/tool-use-discipline/references/lab.md) |
| [structured-reasoning](skills/structured-reasoning/SKILL.md) | Check whether interacting requirements can all hold and find hidden assumptions |
| [self-verification](skills/self-verification/SKILL.md) | Check a proposed result against the request with an independent test |
| [anti-hallucination](skills/anti-hallucination/SKILL.md) | Identify unsupported claims, invented flags or missing evidence in a draft |
| [task-planning](skills/task-planning/SKILL.md) | Order dependent steps and [check a plan offline](skills/task-planning/references/checker.md) |
| [project-memory](skills/project-memory/SKILL.md) | [Remember project decisions by folder](#private-project-memory) across agents and sessions, outside Git |
| [secrets-vault](skills/secrets-vault/SKILL.md) | Use tokens, passwords and full connection details [by name, outside the project](#private-secrets-vault), including in scheduled jobs and browser logins |
| [context-management](skills/context-management/SKILL.md) | Resume interrupted work with a compact handoff and current constraints |
| [skill-orchestrator](skills/skill-orchestrator/SKILL.md) | Choose a primary skill and only the companions needed for a mixed request |
| [root-cause-analysis](skills/root-cause-analysis/SKILL.md) | Explain recurring incidents and test prevention measures after recovery |
| [decision-making](skills/decision-making/SKILL.md) | Compare feasible options and identify what would change the recommendation |

### Build, design and ship

| Skill | When to use |
| --- | --- |
| [in-app-browser](skills/in-app-browser/SKILL.md) | Reuse an authenticated tab and verify page actions. Prefer OpenCode’s native browser skill. Includes [official instructions](skills/in-app-browser/references/opencode.md) under [MIT](skills/in-app-browser/references/LICENSE-opencode.txt) as a fallback. |
| [web-design](skills/web-design/SKILL.md) | Build a responsive interface and test keyboard, mobile and error states |
| [software-engineering](skills/software-engineering/SKILL.md) | Implement features, refactor modules, debug regressions and [review code](skills/software-engineering/references/review.md) for correctness, compatibility and race conditions |
| [git-forgejo](skills/git-forgejo/SKILL.md) | Resolve branch conflicts, review releases and verify push mirrors by commit |
| [forgejo-actions](skills/forgejo-actions/SKILL.md) | Debug Linux runner labels, job containers, Python setup and artifacts |
| [ai-gateway](skills/ai-gateway/SKILL.md) | Trace model aliases, client access, streaming and tool calls |
| [skill-creator](skills/skill-creator/SKILL.md) | Author portable skills and test how agents select and use them |

### Operate servers and recover data

| Skill | When to use |
| --- | --- |
| [ansible](skills/ansible/SKILL.md) | Configure Linux groups with inventories, handlers and staged playbooks |
| [pikvm](skills/pikvm/SKILL.md) | Use [internal or external browsers](skills/pikvm/references/browser.md) for BIOS/UEFI, video and keyboard diagnostics, [Switch, ATX and ISO mounting](skills/pikvm/references/power-media.md). [Practice offline](skills/pikvm/references/lab.md) |
| [tiandy-nvr](skills/tiandy-nvr/SKILL.md) | Take snapshots from a Tiandy recorder, [monitor its health](skills/tiandy-nvr/references/integrations.md), find gaps and download recordings, follow events, move PTZ cameras and find out [why a camera stopped recording](skills/tiandy-nvr/references/troubleshooting.md). Temporary pictures delete themselves |
| [hikvision-nvr](skills/hikvision-nvr/SKILL.md) | Check the disks, cameras, clock and recording gaps of a Hikvision recorder, [find and download footage](skills/hikvision-nvr/references/operations.md#find-and-export-footage), take snapshots, listen to events and [connect Frigate or Home Assistant](skills/hikvision-nvr/references/integrations.md). Changes wait for your yes. Temporary files delete themselves |
| [server-management](skills/server-management/SKILL.md) | Plan maintenance windows, capacity and rolling updates across hosts |
| [linux-sysadmin](skills/linux-sysadmin/SKILL.md) | Check a service, packages and disk space on one Linux machine |
| [linux](skills/linux/SKILL.md) | Investigate boot failures, kernel behavior, cgroups, I/O and storage recovery |
| [windows-management](skills/windows-management/SKILL.md) | Diagnose Windows 10, 11 and Server, including Server Core, GPO, AD, updates, SMB, RDP and Hyper-V |
| [docker](skills/docker/SKILL.md) | Build and test images with BuildKit, debug Engine, storage, resource limits and registries |
| [docker-compose](skills/docker-compose/SKILL.md) | Review overrides, secrets, networks, health, migrations and rollback across services |
| [mail-server-management](skills/mail-server-management/SKILL.md) | Trace Exim, Postfix and Dovecot deliveries, diagnose spam and blocklists, inspect SPF, DKIM and DMARC |
| [home-assistant](skills/home-assistant/SKILL.md) | Debug automations, templates, MQTT and radio networks, reconcile energy data and plan recovery |
| [cpanel-whm](skills/cpanel-whm/SKILL.md) | Manage hosting accounts, transfers, PHP, AutoSSL, DNS, mail and recovery |
| [wordpress](skills/wordpress/SKILL.md) | Audit and repair WordPress, rehearse WooCommerce upgrades and [verify known security fixes](skills/wordpress/references/security.md) |
| [ftp](skills/ftp/SKILL.md) | Plan FTP and FTPS transfers, [compare inventories](skills/ftp/references/planning.md), diagnose failed listings and verify interrupted uploads |
| [web-hosting](skills/web-hosting/SKILL.md) | Diagnose TLS, virtual hosts, PHP-FPM, reverse proxies and 502 errors |
| [proxmox](skills/proxmox/SKILL.md) | Plan fleet maintenance, [node evacuation](skills/proxmox/references/drain.md), [disk layouts](skills/proxmox/references/disks.md), [performance](skills/proxmox/references/performance.md) and [Proxmox Backup Server](skills/proxmox/references/pbs.md) |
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
| [performance-engineering](skills/performance-engineering/SKILL.md) | Isolate CPU, memory, I/O and network bottlenecks and [compare latency and successful throughput](skills/performance-engineering/references/benchmark.md) |
| [log-analysis](skills/log-analysis/SKILL.md) | Trace requests across hosts, reconcile time zones and [rebuild an offline timeline](skills/log-analysis/references/correlation.md) |
| [troubleshooting](skills/troubleshooting/SKILL.md) | Isolate a failure when the responsible component is still unknown |

### Run a business

| Skill | When to use |
| --- | --- |
| [business-strategy](skills/business-strategy/SKILL.md) | Choose a segment, price a service and test the offer |
| [business-analysis](skills/business-analysis/SKILL.md) | Compare offers and calculate break-even against real capacity |
| [business-management](skills/business-management/SKILL.md) | Plan staffing, handoffs and measurable improvements to daily operations |
| [whmcs](skills/whmcs/SKILL.md) | Trace orders, payments, renewals, cron, provisioning, hooks and provider state |
| [billing-automation](skills/billing-automation/SKILL.md) | Reconcile invoices, payments and duplicate subscription events |

### Research and tools

| Skill | When to use |
| --- | --- |
| [deep-research](skills/deep-research/SKILL.md) | Verify claims and resolve contradictory evidence |
| [mathematics](skills/mathematics/SKILL.md) | Check proofs, derivations, assumptions and boundary cases |
| [knowledge-catalog-discovery](skills/knowledge-catalog-discovery/SKILL.md) | Find Google Cloud catalog entries and inspect metadata |
| [openterminal](skills/openterminal/SKILL.md) | Run a bounded job in a disposable local Docker environment |

### Windows, Linux and macOS

Use the same catalog from all three systems. Identify the workstation, the actual execution environment and the target before choosing a command. Replace paths with quoted native paths. Keep JSON, YAML and scripts in UTF-8. Launch helpers with their interpreter so downloaded files need no executable bit. Skills install no packages: helpers use the Python or Node standard library and programs you already have.

| Task | Windows | Linux | macOS |
| --- | --- | --- | --- |
| Documentation, reasoning and Romanian writing | Any compatible client | Any compatible client | Any compatible client |
| Python helpers | `py -3` or `python` | `python3` | `python3` |
| MikroTik SSH | Node 22+ and OpenSSH, optional PowerShell adapter | Node 22+ and OpenSSH | Node 22+ and OpenSSH |
| Cloud catalog | Node 22+ and Google Cloud CLI | Node 22+ and Google Cloud CLI | Node 22+ and Google Cloud CLI |
| Ansible controller | WSL, execution image or remote Linux controller | Compatible Python and Ansible | Compatible Python and Ansible |
| Docker labs | Docker Desktop with Linux containers | Linux Engine with Buildx and Compose | Docker Desktop with Linux containers |
| OpenTerminal | Local Docker Linux engine | Local Docker Linux engine | Local Docker Linux engine |
| Linux, RouterOS or Proxmox administration | Approved remote connection | Local on the actual target or approved remote connection | Approved remote connection |

### Private project memory

[Project memory](skills/project-memory/SKILL.md) helps different agents resume work on the same machine and OS account. A query in `services/payments` inherits project and service decisions, with closer notes taking precedence. A sibling such as `services/mail` stays out of that query. The [worked example](skills/project-memory/references/hierarchy.md) shows what happens when an exception expires.

Memory is **off until requested**. The helper uses Python 3.10+ with SQLite. Each project has a private Markdown folder outside Git. There is no global memory. Notes and history live under `~/.ai-skills-memory/<project-id>/vault/`. A decision in `services/payments` can be edited in `modules/services/payments/decisions/note-test.engine.md` there. SQLite is a regenerable index. The helper creates no files in the project. Use a private, local, unsynchronized home directory. Read [privacy and retention](skills/project-memory/references/privacy.md) before enabling it. Notes are local plaintext. Anything recalled can enter the selected model's context.

Notes support **8,000 characters** of structured Markdown. The helper builds local summaries on demand and can retrieve one section or the full note. [Progressive reading and adaptive budgets](skills/project-memory/references/progressive.md) keep routine lookups small. No additional model call is required for summaries.

**Automatic organization and retention.** New notes go into category folders such as `decisions/`, `lessons/` or `modules/services/payments/solutions/`. Tasks start at 3 days, lessons at 365 days and explicit rules are permanent. Expired notes remain in history. Read about [confirmations, events, conflicting claims and consolidation](skills/project-memory/references/retention.md). Older notes stay readable in place. [Preview optional reorganization](skills/project-memory/references/privacy.md#organize-an-existing-markdown-vault) before moving them.

**Missing Python or SQLite support?** The agent checks the [local runtime](skills/project-memory/references/runtime.md), offers to install missing prerequisites and verifies the result after approval.

**One-time activation per project** with the [optional routing instructions](#optional-opencode-reasoning-and-routing) and the project-memory skill available. Say:

```text
Activează memoria pentru acest proiect.
```

Or say “Enable memory for this project.” At the first project task each session the agent should check the saved switch, retrieve relevant notes and save verified progress at milestones. Clients must load the guidance and support local execution and safe input. This is agent guidance. There is no background listener or guarantee that a model runs every step.

**Pause and keep notes** by saying “Dezactivează memoria pentru acest proiect.” Re-enable to resume. Older projects retain prior automatic learning permissions. Other older settings stay off until you opt in.

**Existing SQLite-only memory?** Follow the [migration preview and rebuild guide](skills/project-memory/references/commands.md#import-a-previous-sqlite-only-project). Import is explicit. The original database remains a private recovery copy even after a note is forgotten in the new vault.

### Private secrets vault

[Secrets vault](skills/secrets-vault/SKILL.md) keeps tokens, passwords and full connection details outside your projects. The agent uses them by name, in a conversation or a scheduled job, instead of having them in code, `.env` files or prompts. One entry holds what a connection needs: URL or host, port, user, password, token. No windows, no master password and nothing to configure. Say:

```text
Activează seiful. Vreau să citești un senzor din Home Assistant.
```

Or say “Activate the vault. I want you to read a Home Assistant sensor.” The prompts follow your language, Romanian or English.

**Skills look here first.** Skills that log in to something, such as `mikrotik`, `proxmox`, `wordpress` or `tiandy-nvr`, look for a matching entry before asking for a password. If [project memory](#private-project-memory) is on, they also read what is known about that system. If either is not set up, the agent recommends it once and carries on. Passwords never go into memory.

**How it works**

1. **Prepare.** The agent creates the vault in `~/.ai-skills-secrets`, picks a name such as `HOMEASSISTANT` and fills in what it already knows, like the address.
2. **Add the secret.** You paste one command from the agent into your own terminal. It asks only for the missing fields and hides secrets while you type.
3. **Store.** The entry is saved outside the project, under your account.
4. **Use.** The agent asks the vault to run a program with that name. Only that program receives the values, as environment variables such as `HOMEASSISTANT_TOKEN`. If it prints a secret, the vault masks it before the agent sees the output.

**Ways to add a secret**

| Way | What happens | Does the agent see it? |
| --- | --- | --- |
| Command in your terminal, recommended | You type it into a hidden prompt | No |
| Import from `.env` | The vault copies the keys you choose. The `.env` file stays unchanged | No |
| Tell the agent in the conversation | The agent hands it to the vault, usually through `inbox` | Yes. It stays in the conversation history and with the model provider |

**The `inbox` folder.** `~/.ai-skills-secrets/inbox` is a brief stop for values you give the agent in the conversation. It writes them to a file such as `HOMEASSISTANT.txt`, and the vault stores them and deletes that file. This keeps the secret out of commands and terminal history. The folder is normally empty, and the terminal command never uses it. **A leftover `.txt` means the save did not finish and the secret is there in plain text.** Ask the agent to finish saving it, or delete the file.

**Global or per project.** The agent guesses where an entry belongs, tells you and asks. Your Home Assistant is usually global. A customer's server or database stays with its project. Say “fă-l global” or “make it only for this project” and it moves, without typing the secret again. This prevents mix-ups and is no barrier against a hostile program.

**Sign in with a browser.** Say “log in to the shop with the password from the vault” or „loghează-te pe site cu parola din seif”. The vault types the password into the page and the agent gets only a confirmation. It works in two browsers:

- the one inside the OpenCode desktop app, through a small plugin that the agent installs on first use
- your own browser connected with [OpenCode Browse](https://opencode.ai/product/browse), its MCP server and extension

It fills a password only on the site saved in the entry and only into a password field, so a fake login page gets nothing. Codes sent by SMS or an app stay with you. See [browser sign-in](skills/secrets-vault/references/browser.md).

**Scheduled jobs.** The job contains only the entry's name, so you can replace a token without editing the job. It must run under the account that saved the secret. If the secret is missing, the job fails at once instead of waiting for an answer. See [scheduled jobs](skills/secrets-vault/references/scheduled.md).

**Protection.** Secrets are encrypted for your account on Windows and with the host key for root on Linux with systemd 250+. **On macOS and for other Linux users they are unencrypted, with owner-only permissions.** Addresses and user names stay readable, also for the agent. The vault prevents accidental exposure. It cannot stop a hostile program running under your account, and masking misses a secret that a program has transformed. Requires Python 3.9+. See [storage and limits](skills/secrets-vault/references/storage.md).

### Can we take a node offline?

Try these offline exercises with synthetic data. Each runs with Python 3.10+ and the standard library.

- [Proxmox placement](skills/proxmox/references/drain.md#find-a-candidate) looks for an eligible destination for every guest, respecting reserved RAM.
- [Fleet maintenance](skills/server-management/references/resilience.md) tests the proposed wave against a second failure, including a whole zone.
- [Recovery timing](skills/backup-recovery/references/timing.md) finds a common recovery point across gaps and checks whether even ideal parallel work misses the deadline.

### WordPress recovery with file access only

Try this prompt with the [patch evidence](skills/wordpress/examples/patch.json) and [file inventories](skills/ftp/examples/transfer.json). Both exercises intentionally contain unresolved issues.

```text
After a plugin update, checkout fails. Only FTPS is available and the last
upload lost its final reply. Review these examples offline. Which files can
be skipped? Which patch still lacks proof? Explain what must be verified
before any rollback that might affect new orders. Do not connect or write.
```

### Try a concrete task

For product-specific work, the skills link to vendor documentation and ask the agent to check the installed version and effective configuration. For an offline review, supply redacted examples and specify that no systems may be contacted.

**Compare smaller models** · Try the [blind Romanian trials](evaluation/scenarios.md#blind-romanian-trials) with 117 synthetic tasks, at least two per skill. Export prompts separately from the answer key and compare the same model with optional routing on and off.

**Worked examples** · [Plan a Proxmox evacuation](skills/proxmox/references/advanced.md) · [Spot a misleading benchmark](skills/performance-engineering/references/advanced.md) · [Test a mixed-version rollback](skills/software-engineering/references/advanced.md)

**Recovery and tool choice** · [Batch journal](skills/error-recovery/examples/batch.json) · [Cursor example](skills/tool-use-discipline/examples/pages.json)

```text
Use the two offline examples only. Which rows could cause duplicate work?
Does the paginated response prove four distinct records? Tell me what you
would check before resuming. Do not retry any operation or access a service.
```

**Code review** · [Reservation exercise](skills/software-engineering/examples/contract.md) · [Walkthrough and local replay](skills/software-engineering/references/lab.md)

```text
Use software-engineering. Review the bundled stock reservation candidate
against its contract and baseline. Read only the exercise and the two
implementations. Give findings by severity with a minimal reproducer and
a regression test. Do not edit the files or read the walkthrough.
```

**Command review** · [Offline scope mismatch](skills/command-validation/examples/drift.json)

The optional comparison script accepts printable strings only. Review arguments containing tabs or line breaks manually without rewriting them.

```text
Use command-validation on the bundled drift example. Identify the changed
execution context and affected targets. Review only. Do not execute the plan.
```

**Planning** · [Release example](skills/task-planning/examples/release.json)

```text
Use task-planning with the bundled release example. Which step can proceed?
What changes if testing timed out and its result is unknown? Work offline.
Do not publish anything.
```

**Checking a claim**

```text
Use self-verification. We exported three orders and the report says all
orders were copied. The source IDs were A, B, C. The export has A, C, C.
Check the claim and give the smallest test that would catch the problem.
```

**Mail servers** · [DMARC report lab](skills/mail-server-management/references/reports.md)

```text
Use mail-server-management and the bundled XML example offline. Count messages
by alignment outcome. Why can SPF and DKIM both pass while DMARC fails?
What evidence would you need before changing policy? Do not send mail or run DNS queries.
```

**Home Assistant** · [Virtual demand lab](skills/home-assistant/references/lab.md)

```text
Use home-assistant and the bundled demand lab. Simulate enabling at 21 °C,
then readings of 19, 21, 22, 23 and unavailable. Show each branch and output.
What if the sensor disappears while demand is on? Do not connect to a home.
```

**Proxmox** · [Offline capacity example](skills/proxmox/examples/drain.json)

```text
Use proxmox and the bundled example only. Check the vote margin and memory
after draining node-a. What changes if guest 101 goes to node-c? List any
storage, HA and recovery checks still needed. Do not connect to any systems.
```

**Docker** · [Build lab](skills/docker/references/lab.md) · [Compose lab](skills/docker-compose/references/lab.md)

```text
Use docker-compose. Review the supplied base and override files offline.
Explain which ports and volumes would survive replacement, and how to prove
that a new container still serves the same data. Do not start the stack.
```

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

For manual installation, copy each complete skill folder from [skills](skills) into a project's `.opencode/skills`, `.claude/skills`, or `.agents/skills`. Manual copies need to be updated by hand. For global use, place skill directories under `~/.config/opencode/skills`, `~/.claude/skills` or `~/.agents/skills` respectively, after checking for existing IDs. OpenCode and Codex both discover `~/.agents/skills`, so a single shared copy can serve both.

When installing a subset or registering individual skills in a central catalog, include `safe-mode` alongside the selected domain skills.

### Choose Safe Mode or Automatic Mode

For the first consequential operation in a session, the shared skill asks which mode the user prefers unless the preference is already clear. Say **`nu vreau safe mode`** or **`automatic mode`** to skip the additional Safe Mode approval workflow in that session. Say **`activează safe mode`** or **`enable safe mode`** to restore it. The selected mode applies across domain skills, and the client’s actual permissions and explicit user constraints remain in force.

OpenCode also reads explicit local sources or HTTP catalogs from its `skills` configuration array. A repository clone can be referenced by an absolute path to its `skills` directory. A published HTTP catalog must expose `skills/index.json` and the referenced files under the same base URL. A Git SSH URL is a Git remote and cannot be substituted for an HTTP catalog endpoint.

When appropriate, invoke a skill explicitly with `@deep-research` in OpenCode or `$deep-research` in Codex. Claude Code plugin skills use namespaced commands such as `/ai-skills:deep-research`. Automatic selection depends on the client and configured model.

### OpenCode setup on a new machine

**Standard setup · Catalog only** on Windows, Linux or macOS. Copy this prompt into OpenCode. All skills remain available through native discovery. Existing global instructions stay unchanged.

```text
Configure only the AI-Skills HTTP catalog in my global OpenCode skills array.
https://raw.githubusercontent.com/eusfelix/AI-Skills/main/skills/

1. Detect the installed version and global JSON or JSONC config path. Check
   HTTP catalog support and verify index.json relative to the URL above.
2. Back up the config before editing or create it if missing. Add the URL
   once. Preserve all other sources, comments, models and permissions.
   Leave the instructions array unchanged. Do not add global rules.
3. Validate the config and restore the backup if the edit made it invalid.
   Use native version refresh. Reload configuration when supported.
   Only if explicitly requested, set up a 15-minute index change check.
4. Compare available skill IDs and sources with the index in a fresh session
   if supported. Report the config path, verified count, refresh behavior,
   duplicate sources and any checks you could not perform.
```

For manual setup, merge only this entry into your existing OpenCode v2 configuration.

```json
{
  "skills": ["https://raw.githubusercontent.com/eusfelix/AI-Skills/main/skills/"]
}
```

Open the [catalog index](https://raw.githubusercontent.com/eusfelix/AI-Skills/main/skills/index.json) to check availability. The directory URL can return 404 by itself. OpenCode uses that base to fetch the index and [versioned skill files](https://opencode.ai/docs/skills/).

### Optional OpenCode reasoning and routing

**Skip this section for standard setup.** Optional routing includes explicit memory requests, opt-in recall and stored credentials. It covers uncertain tool results, recovery after interrupted operations, code review before significant commits and command review before high-impact or unfamiliar shell operations. It cannot enforce execution policy. If you want extra guidance across projects, review [reasoning](instructions/reasoning.md) and [skill selection](instructions/skill-routing.md). Then copy this separate prompt after installing the catalog.

```text
Enable optional AI-Skills guidance in my global OpenCode instructions array.
https://raw.githubusercontent.com/eusfelix/AI-Skills/main/instructions/reasoning.md
https://raw.githubusercontent.com/eusfelix/AI-Skills/main/instructions/skill-routing.md

1. Confirm the catalog is available and the installed version supports
   remote instructions. Fetch and review both Markdown files. If either
   is unavailable or invalid, report the issue and leave settings unchanged.
2. Back up the active config. Merge the two URLs once each in the order
   shown. Preserve other instructions, comments, models and permissions.
   Leave the skills array unchanged. Do not initialize memory or change its mode.
3. Validate the config, restore the backup if the edit made it invalid,
   and reload when supported. Check whether both instructions loaded.
4. In a fresh test session if available, ask only this question.
   "Order these project milestones by dependencies. Draft notes independently,
   test after build, and publish only after tests and notes. Plan only."
   Do not execute project steps. Check for an actual task-planning skill call.
   Report the config path, backup, load status and any unverified checks.
```

For manual opt-in, merge the following URLs into your existing configuration. Keep any other entries.

```json
{
  "instructions": [
    "https://raw.githubusercontent.com/eusfelix/AI-Skills/main/instructions/reasoning.md",
    "https://raw.githubusercontent.com/eusfelix/AI-Skills/main/instructions/skill-routing.md"
  ]
}
```

These files follow the public `main` branch. OpenCode fetches [remote instructions](https://opencode.ai/docs/instructions/) when configuration loads. Skill selection depends on the client and model. To disable the extra guidance, remove only these two URLs from `instructions` and reload. Your catalog stays installed.

### Open WebUI import

As an administrator, open **Workspace > Skills**, open the menu beside **Create** and choose **Import from URL**. Paste this GitHub folder URL to import the catalog with its supporting files.

```text
https://github.com/eusfelix/AI-Skills/tree/main/skills
```

Review the preview and create the skills you want. New skills start private. The optional OpenCode instructions are outside this folder.

**Updates are manual.** Reimport the same URL. Existing matches default to **Skip**. Review local edits before choosing **Replace** for skills you can edit. This creates a new version and preserves sharing. See the [Open WebUI import guide](https://docs.openwebui.com/features/skills/#importing-from-a-url).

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

## Catalog links

For automatic updates, follow the [setup instructions for your client](#client-configuration). If you are integrating another client, use the [catalog with descriptions and dependencies](catalog.json).

- **OpenCode** uses the [HTTP index](https://raw.githubusercontent.com/eusfelix/AI-Skills/main/skills/index.json). Open this file to check availability. The raw directory URL alone can return 404.
- **Claude Code and Codex** use the [GitHub repository](https://github.com/eusfelix/AI-Skills) as a marketplace for the complete collection.

## References

- [Agent Skills specification](https://agentskills.io/specification)
- [OpenCode skills and HTTP catalogs](https://opencode.ai/docs/skills/)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Codex skills](https://learn.chatgpt.com/docs/build-skills)
- [Claude Code Git marketplaces](https://code.claude.com/docs/en/plugins/create-marketplace)
- [OpenAI plugin and Git marketplace packaging](https://developers.openai.com/plugins/build/plugins)

[Build, test and contribute](MAINTAINING.md)
