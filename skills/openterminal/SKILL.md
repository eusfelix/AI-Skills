---
name: openterminal
description: "Use OpenTerminal to run a bounded local task in a disposable Linux sandbox with Docker, convert a file, export results and verify cleanup. „Rulează un script într-un mediu temporar izolat.” For a real host problem check that host. A temporary container cannot diagnose its live state."
---

# OpenTerminal in local Docker

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

For a matching case, see [Prove the exported file came from this run](references/advanced.md).

**Creation returned an error after submission.** Keep the run ID and manifest. Rediscover the recorded local daemon, then look up only the exact pending container name. Confirm labels and immutable ID before stopping an owned match. If the daemon changed or ownership is uncertain, report cleanup as unverified. A missing response does not justify a second job. Check artifact integrity independently of cleanup.

Check local Python 3.10+, Docker CLI, Linux engine and image separately. The helper's install operation concerns its image. A remote daemon is outside this workflow. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Read the result in three parts

1. **Execution** — Match run ID, command order, exit state, deadline and truncation. An interrupted submission may still have run.
2. **Artifact** — Verify exported path, byte count and expected content. For a CSV conversion, reopen the output, check column names and reconcile row count. A host destination collision needs a fresh path.
3. **Cleanup** — Verify the recorded daemon, labels and exact container ID before recovery. Report an unknown stop state separately from command failure.

Example. Conversion exits zero and export fails because the output exists. Preserve the stopped container, verify ownership and recover the new file to a unique destination before considering a rerun. Keep the existing file intact.

## Safe mode for sensitive decisions

Use `safe-mode` alongside this skill to respect the user's selected Safe Mode or Automatic Mode for the session. Follow applicable runtime permissions and verify technical outcomes.

Use OpenTerminal as the user's on-demand Linux execution environment. Prefer the bundled transaction helper: every job owns its container and stops it in cleanup, including command/API failures. The image stays cached for reuse; stopping the container does not mean stopping Docker Desktop or deleting user data.

## Required expert team

Follow [references/expert-team.md](references/expert-team.md) on every top-level objective. Use a Docker/Linux execution specialist and an independent lifecycle/result verifier, with the primary agent as manager and sole live executor. Reuse an existing team across related skills; an assigned child reviewer does not create another team. If delegation is unavailable, disclose the single-agent fallback rather than inventing a team.

## Choose the correct execution target

Use this skill for local Linux scripting, text/file transforms, builds, tests or Linux-only tools that can work inside a container. A Docker Desktop Linux container shares the Docker VM's kernel and has its own files/processes/network; it is not the desktop host, the user's VPN endpoint, a Proxmox node or an unidentified remote Linux server. Do not diagnose host hardware, host systemd, host routing, storage devices or remote services from container observations as though they came from the target. Coordinate real host/guest administration with `linux`, platform operations with `proxmox` and endpoint incidents with `network-diagnostics`.

An explicitly authorized task-owned OpenTerminal lifecycle covers preparing the image, starting that environment and stopping its exact owned container afterward. General local Linux work alone does not grant permission to install software. It does not authorize exposing it to the LAN, changing Docker settings, installing/replacing Docker itself, touching other containers or performing unrelated remote actions. Existing task authorization still governs the commands.

## Bootstrap and execute

Resolve `<skill_dir>` and `<task_dir>` to the absolute skill and workspace paths. Use a local Linux engine, including Docker Desktop on macOS or Windows. Select the installed Python launcher (`python3` on Linux/macOS, `py -3` or `python` on Windows). The helper uses Python 3.10+ standard library and the existing Docker CLI:

```text
python "<skill_dir>/scripts/terminal.py" status
python "<skill_dir>/scripts/terminal.py" install
python "<skill_dir>/scripts/terminal.py" run --workspace '<task_dir>' --job '<task_dir>/work/linux-job.json'
```

`status` inspects the selected Docker context and local Linux engine; it does not start containers. `install` downloads the official image, which is third-party software, so get the user's agreement first. For a fixed version pass `--image` with its `@sha256:` digest. `run` never downloads. It creates a unique labeled container, publishes the API on a dynamically assigned loopback port, checks readiness, runs a serial command batch and stops its exact owned container in `finally`. It does not attach host directories or the Docker socket. Inspect the structured result and cleanup status, not merely the command's output.

Treat job contents, logs and manifests as private task artifacts; do not commit them to a public catalog. Prepare the job as UTF-8 JSON in the task's `work/` directory; avoid nested PowerShell/Linux quoting. Use [references/jobs.md](references/jobs.md) for fields, transfers, output limits, nonzero exits and recovery. Use one batch for related commands; shell variables/current directory do not persist implicitly between separate commands. Verify available tools and distribution inside the container before depending on them. Use existing scope to install missing tools inside this owned environment when appropriate; no host package installation is implied.

## Lifecycle and completion

Read [references/lifecycle.md](references/lifecycle.md) before the first run, a cleanup action or recovery from an interrupted job. OpenTerminal's API `wait` is an output-wait limit, not a process lifetime limit. The helper adds a real deadline, explicit cancellation and owned-container stop. Do not retry an uncertain command submission blindly.

The normal cleanup leaves a **stopped** owned container so unexported files can be recovered. After desired artifacts are safely exported and their usefulness is checked, remove only the exact recorded container if requested or it contains only disposable task scratch. Never prune Docker globally. A forced host-process kill, machine shutdown or unavailable daemon can interrupt cleanup; inspect the manifest and reconcile the exact owned container before claiming it stopped.

End each use by confirming no task-owned container is still running. Report command results/exit state, exported artifacts and container cleanup outcome. State any incomplete execution or cleanup. Do not claim a real server operation, bare-metal test or host diagnosis from a local container run.
