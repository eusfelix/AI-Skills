---
name: docker-compose
description: "Use when services in a Docker Compose stack cannot communicate, restart repeatedly or lose data after an upgrade. Inspect compose.yaml, overrides, profiles, secrets, service DNS, health checks, dependency order and volume identity. „Nu comunică serviciile din Compose între ele.” For image builds use docker."
---

# Docker Compose operations

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Use this skill when Compose owns the service or the task is to write a Compose project. For a Dockerfile, daemon or standalone runtime incident use `docker` for that layer. For an isolated local script use `openterminal`.

For a matching case, see [Recover apparently missing data after a project rename](references/advanced.md).

**A dependency is healthy but clients fail.** Read the health probe from the effective model and identify where it runs. A local socket probe inside the database can succeed while the application resolves a different service or uses the published host port. From the affected service context verify the shared network, service name and container port. Exercise one bounded application read and check reconnection after an authorized replacement.

Check the Compose implementation and its version in the invoking shell. A working Docker CLI alone does not establish Compose availability. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Identify the project before acting

1. On Windows, Linux or macOS establish the actual Docker context, daemon OS, architecture, Compose version and deployment owner. Check `docker compose version` and installed subcommand help. Distinguish the CLI directory from the daemon's bind paths. On Desktop check path sharing, filename case and WSL boundaries.
2. Recover the exact project name, file order, project directory, profiles, interpolation inputs and active deployment command. Retain them for every check, change and recovery action. If management is delegated to another tool, use that owner's desired state.
3. Reuse the selected `safe-mode` preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a Compose engineer and an independent reviewer of data integrity, access and rollback.

Use the [Compose CLI reference](https://docs.docker.com/reference/cli/docker/compose/) as a starting point. Resolve differences against the installed plugin and actual rendered model. A documented default may be overridden by project settings.

## Choose a branch

| Signal | Discriminating check | Guide |
| --- | --- | --- |
| Wrong variables, ports or unexpected project | Compare the effective model with the live project's labels | [Configuration and merge rules](references/model.md) |
| DB appears empty after rename | Stop new writes within scope. Compare old and new mount identities before initialization or restore | [Release and recovery](references/release.md) |
| Starts in the wrong order or loses a dependency | Separate container start, health, successful initialization and later reconnection | [Runtime checks](references/runtime.md) |
| Host can connect but another service cannot | Check the actual caller, shared network, service DNS, internal port and listener | [Runtime checks](references/runtime.md) |
| Upgrade or migration requested | Compare immutable images, data compatibility, recovery window and services affected | [Release and recovery](references/release.md) |

For a new stack deliver the actual Compose files, required inputs without secrets, volume ownership, network visibility, validation and recovery commands. For an incident deliver observed model versus live state, the first divergent layer, smallest authorized correction and client-level proof. Record what remains untested.

Example. The host can reach port 15432 while the app calls localhost:15432 in its own container. For a database called db listening on port 5432 on a shared network, test db:5432 from the app. An authentication error after a successful connection moves the investigation to account scope, credentials and grants.

Practice the [isolated three-service lab](references/lab.md) to verify ordering, service discovery and retention across replacement.
