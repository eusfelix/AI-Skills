# Maintaining AI Skills

Forgejo is the authoritative development repository. Its automatic push mirror publishes the `main` branch to [GitHub](https://github.com/eusfelix/AI-Skills) on commits and at 15-minute intervals. Make repository changes in Forgejo so both catalogs stay synchronized.

## Review risky changes before publishing

The [offline guard](scripts/check_injections.py) runs before the build and helper tests. It reads committed Git blobs without executing them. Pushes compare against the previous tip, new branches against their common ancestor with the default branch and pull requests against the base commit. The pull request step uses the guard from the base revision. Manual workflow dispatch checks all committed inputs.

Coverage includes skills, auxiliary scripts, examples, references, optional global instructions, catalog and plugin manifests. A changed file is checked in full, even if the suspect line predates the edit. The guard flags selected English and Romanian instruction overrides, requests for secrets, concealed actions, hidden controls and some download or execution patterns. It rejects links, unexpected file types, invalid UTF-8 and files exceeding 1 MiB or a combined 32 MiB. Logs show a path, line and rule, with up to 50 findings. Exit 1 requires review. Exit 2 means the check could not complete.

Run the synthetic tests without scanning the catalog.

```sh
python -I -B tests/test_injection_guard.py
```

For local review use `python -I -B scripts/check_injections.py --base FULL_COMMIT_ID` or explicitly select `--all`. These commands inspect HEAD. Uncommitted edits are outside the comparison.

Investigate flagged text in context before accepting it. For legitimate examples, prefer inert descriptions or add a regression test and narrow the rule under independent review. Keep any credentials out of issue reports. Review workflow, guard and executable changes manually. A clean result cannot establish that arbitrary code, natural language or linked external content is safe.

To prevent a failed change from reaching a mirror, require successful checks before merging, restrict direct pushes and protect changes to the workflow itself. Coordinate any branch policy with the catalog regeneration job that currently pushes to main. A push job can stop subsequent build steps but cannot retract an already published commit. Keep untrusted jobs isolated from credentials and privileged runners.

## Keep project memory out of the catalog

Run `python -I -B tests/test_project_memory.py` with synthetic homes and temporary repositories. Keep the helper independent of installed client code and Git shell commands. Never bundle a user's database. The guard checks tracked filenames throughout this repository for misplaced memory stores. Local builds also reject private memory filenames and SQLite headers inside skills.

## Build and validate

The repository runner uses Python 3.10+ and Node.js 22+ for the JavaScript tests, without packages. Use the installed Python launcher listed in the [platform table](README.md#windows-linux-and-macos). No network is needed. Two example tests read nested YAML and are skipped where PyYAML is absent. CI installs it from the signed Debian package `python3-yaml` and always runs them.

```sh
python scripts/catalog.py build
python scripts/catalog.py check
python -B scripts/check_selection.py
python -B -m unittest -v evaluation.test_instructions
python -B -m unittest discover -s tests
python -B skills/skill-creator/scripts/self_test.py
node --test tests/portable.test.js
```

The runner validates source files, generates native catalogs and plugin manifests in Git, and builds deterministic distribution packages in `dist/`. It outputs equivalent source directories for each client and one ZIP per skill. The offline tests compare the packaged bytes with the sources, check README and scenario coverage, and exercise the break-even and network helpers. Use the [small-model trials](evaluation/scenarios.md#small-model-trials) to evaluate agent behavior separately. Add a synthetic [Romanian behavior case](evaluation/scenarios.md#blind-romanian-trials) for each new skill. The test suite checks catalog coverage and separation of prompts from scoring keys.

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

## Global instructions

OpenCode loads [reasoning](instructions/reasoning.md) and [routing](instructions/skill-routing.md) directly from their public URLs when configured. They stay outside the versioned skill folders. Changes to these files alone do not bump plugin versions. Keep them short because they apply across projects.

The runner checks their combined 480-word budget, the fifteen skill routes, all referenced skill IDs in both indexes, and the separation of the [catalog prompt](README.md#opencode-setup-on-a-new-machine) and [optional instructions](README.md#optional-opencode-reasoning-and-routing) in both prompts and JSON examples. Reserve inline code in both instruction files for exact skill IDs and the `skill` tool. Keep one Markdown row per helper. When adding a route, update the expected set in [the tests](evaluation/test_instructions.py) and include bilingual cases in [selection.tsv](evaluation/selection.tsv).

The routing test ranks the actual trigger phrases against the helper, combination and unrelated prompts. It includes a deliberate swapped-route check. This offline suite cannot verify HTTP availability, model decisions or the installed client's active context. Use the README smoke test to observe an actual skill call separately.

## Selection regression checks

The runner uses [selection.tsv](evaluation/selection.tsv) against the generated catalog before publishing. Keep the three fields tab-separated. Each ID needs at least one individual English and one individual Romanian prompt. Use natural requests, including missing diacritics and problems expressed without product names.

| Expected field | Passing result |
| --- | --- |
| `docker-compose` | Unique first choice |
| `linux\|linux-sysadmin` | Any listed alternative wins, including ties confined to the allowed set |
| `git-forgejo+forgejo-actions` | Both appear in the first two positions in either order, without a tie at the cutoff |
| `-` | No candidate matches two distinct content words |

The offline check normalizes case, accents and punctuation, drops common words and scores shared words and adjacent pairs by inverse document frequency. It reads only IDs and descriptions. Prompt labels are used for scoring after ranking. Similar vocabulary in two descriptions can make selection ambiguous. The check flags descriptions outside 200–500 characters, placeholders, low vocabulary and near duplicates. Aim for 250–500 characters, with an English goal, a Romanian example and a boundary or companion when relevant.

This is a lexical regression test. It has no network or model dependency and does not change agent routing. It cannot infer intent, negation, unseen synonyms or native client behavior. For model trials keep expected labels hidden, log the client and model, and compare unfamiliar requests before and after the edit using the [behavioral scenarios](evaluation/scenarios.md).

## No external dependencies

Skills must work without installing packages, because every package is a possible supply chain attack. [tests/test_dependencies.py](tests/test_dependencies.py) fails when a helper imports anything outside the Python or Node standard library, when a skill starts npm, npx, pip or a similar tool, when text tells the agent to run one, or when a package manifest appears in the repository. The only exception is `effect` in the OpenCode plugin of secrets-vault, which OpenCode itself provides. Programs the user already runs, such as Git, OpenSSH, Docker or gcloud, are allowed.

## Language support

Skills are written in English and serve users in any language from one source. [tests/test_languages.py](tests/test_languages.py) fails when a skill lacks the shared language paragraph or a Romanian example in its description. Script output stays in English and the agent explains it. The selection fixtures cover the triggers. These checks do not show which language a model will actually use. Confirm that with the [behavioral scenarios](evaluation/scenarios.md).

## Saved access

Skills that log in to a system share one paragraph and one reference, kept in [skill-creator](skills/skill-creator/references/saved-access.md). Edit that file, then copy it to the other skills. [tests/test_saved_access.py](tests/test_saved_access.py) lists those skills and fails when a copy differs or a skill has only half of the pair. Add a new skill to the list when it uses a password, token or key.

## Maintenance

1. Edit the canonical `SKILL.md` and supporting files for one skill. Keep the description specific and concise, with activation boundaries.
2. Verify representative prompts, neighboring nonmatches and failure cases in [evaluation/scenarios.md](evaluation/scenarios.md).
3. Generate and review the catalogs locally when possible, and inspect the change before merging. CI refreshes generated manifests on `main`. Never add personal information, credentials, internal hostnames, or permission grants to a shared skill.

The Forgejo job exercises Linux. Use the same offline tests on Windows and macOS when available. The offline suite checks transport arguments and packaging. Test a real router and each native OS separately before claiming live compatibility.

- [Forgejo Actions reference](https://forgejo.org/docs/latest/user/actions/reference/)
