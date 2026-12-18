---
name: openterminal
description: Run local Linux commands through OpenTerminal in local Docker, especially from Windows. Install the official image when missing, start a task-owned container, execute and verify commands, export requested files and stop the container automatically. Use when Linux tooling is needed locally; remote server administration and Windows host diagnostics must run against their actual targets.
---

# OpenTerminal in local Docker

## Safe mode for sensitive decisions

Apply `safe-mode` alongside this skill. Verify the exact target, effect and scope of sensitive operations, reuse existing authorization, and continue independent read-only work when approval is missing.

Use OpenTerminal as the user's on-demand Linux execution environment. Prefer the bundled transaction helper: every job owns its container and stops it in cleanup, including command/API failures. The image stays cached for reuse; stopping the container does not mean stopping Docker Desktop or deleting user data.

## Required expert team

Follow [references/expert-team.md](references/expert-team.md) on every top-level objective. Use a Docker/Linux execution specialist and an independent lifecycle/result verifier, with the primary agent as manager and sole live executor. Reuse an existing team across related skills; an assigned child reviewer does not create another team. If delegation is unavailable, disclose the single-agent fallback rather than inventing a team.

## Choose the correct execution target

Use this skill for local Linux scripting, text/file transforms, builds, tests or Linux-only tools that can work inside a container. A Docker Desktop Linux container shares the Docker VM's kernel and has its own files/processes/network; it is not the Windows host, the user's VPN endpoint, a Proxmox node or an unidentified remote Linux server. Do not diagnose host hardware, host systemd, host routing, storage devices or remote services from container observations as though they came from the target. Coordinate real host/guest administration with `linux`, platform operations with `proxmox` and endpoint incidents with `network-diagnostics`.

An explicitly authorized task-owned OpenTerminal lifecycle covers preparing the image, starting that environment and stopping its exact owned container afterward. General local Linux work alone does not grant permission to install software. It does not authorize exposing it to the LAN, changing Docker settings, installing/replacing Docker itself, touching other containers or performing unrelated remote actions. Existing task authorization still governs the commands.

## Bootstrap and execute

Resolve `<skill_dir>` to this installed skill directory. The helper uses Python 3.10+ standard library and the existing Docker CLI:

```powershell
python "<skill_dir>/scripts/terminal.py" status
python "<skill_dir>/scripts/terminal.py" install
python "<skill_dir>/scripts/terminal.py" run --workspace 'C:/path/to/task' --job 'C:/path/to/task/work/linux-job.json'
```

`status` inspects the selected Docker context and local Linux engine; it does not start containers. `install` prepares the official cached image. `run` installs the image if needed, creates a unique labeled container, publishes the API on a dynamically assigned loopback port, checks readiness, runs a serial command batch and stops its exact owned container in `finally`. It does not attach host directories or the Docker socket. Inspect the structured result and cleanup status, not merely the command's output.

Treat job contents, logs and manifests as private task artifacts; do not commit them to a public catalog. Prepare the job as UTF-8 JSON in the task's `work/` directory; avoid nested PowerShell/Linux quoting. Use [references/jobs.md](references/jobs.md) for fields, transfers, output limits, nonzero exits and recovery. Use one batch for related commands; shell variables/current directory do not persist implicitly between separate commands. Verify available tools and distribution inside the container before depending on them. Use existing scope to install missing tools inside this owned environment when appropriate; no host package installation is implied.

## Lifecycle and completion

Read [references/lifecycle.md](references/lifecycle.md) before the first run, a cleanup action or recovery from an interrupted job. OpenTerminal's API `wait` is an output-wait limit, not a process lifetime limit. The helper adds a real deadline, explicit cancellation and owned-container stop. Do not retry an uncertain command submission blindly.

The normal cleanup leaves a **stopped** owned container so unexported files can be recovered. After desired artifacts are safely exported and their usefulness is checked, remove only the exact recorded container if requested or it contains only disposable task scratch. Never prune Docker globally. A forced host-process kill, machine shutdown or unavailable daemon can interrupt cleanup; inspect the manifest and reconcile the exact owned container before claiming it stopped.

End each use by confirming no task-owned container is still running. Report command results/exit state, exported artifacts and container cleanup outcome. State any incomplete execution or cleanup. Do not claim a real server operation, bare-metal test or host diagnosis from a local container run.
