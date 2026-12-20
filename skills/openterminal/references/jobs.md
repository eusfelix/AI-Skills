# Job files and result handling

Run a UTF-8 job file using `terminal.py run --workspace ABSOLUTE_TASK_DIR --job JOB_FILE`. All host file paths for input/export are confined to that explicit workspace; container transfer paths are relative to `/home/user/work`. A Windows path is not a Linux path. No host directory is implicitly mounted.

Use distinct JSON field names, distinct input destinations and fresh export paths. The helper rejects ambiguous jobs before contacting Docker. Keep input and output filenames distinct even on a case-insensitive filesystem.

Example, after replacing the workspace paths with actual locations:

```json
{
  "commands": [
    "uname -s && python3 --version",
    "python3 -c \"from pathlib import Path; Path('result.txt').write_text('Linux execution verified\\n')\""
  ],
  "timeout_seconds": 120,
  "exports": [
    {"source": "result.txt", "destination": "outputs/result.txt"}
  ]
}
```

Commands run serially with a defined working directory in the owned container. Keep related shell state in one command/script, or persist it in a file intentionally. A completed batch stops its container; a later batch is a new environment. Keep scripts, inputs and desired outputs in the task workspace and transfer them explicitly.

Optional `inputs` entries use `source` for a host file inside the workspace and `destination` for a relative container path. `exports` entries reverse those directions: `source` is relative to the container workspace, `destination` is a host path inside the explicit workspace. Use regular files; archive a directory intentionally when needed. Exports do not overwrite an existing host file. Per-file transfers are limited to 50 MiB. Missing tools/files, failed transfers and permission denial are errors, not successful empty output.

`timeout_seconds` is a per-command deadline, 1..3600 seconds (default 120). It is separate from readiness, Docker operation and API request limits. Avoid unbounded polling and do not start a daemon in the background to evade the lifecycle. Use a task-specific short timeout and inspect the real command exit code. If a command fails, retain its evidence; do not report later commands as having run unless they did.

Output/result JSON records the command state, exit code, available output, run/container identity and cleanup status. The manifest preserves the recovery details without storing the API key. Avoid credential-bearing shell strings: job files and command logs are ordinary workspace artifacts, not a secret store. HTTP completion is distinct from Linux process completion, which is distinct from artifact correctness.

Captured output is bounded to 4 MiB per command and 8 MiB across the batch, including serialization overhead. A truncation marker preserves the distinction between a successful command and a complete transcript. If full output is required, write it to an explicit container file and export it within the file limit; printing more does not enlarge the capture budget.

For interruption recovery:

```text
python "<skill_dir>/scripts/terminal.py" cleanup --workspace '<task_dir>' --run-id RUN_UUID
```

After confirming deliverables/evidence were recovered, append `--remove` to remove only that stopped owned container. Do not target other containers or manually edit the manifest to adopt one. If the command outcome was uncertain, inspect exported evidence or the retained stopped filesystem before repeating a mutation.

For a retained stopped container, the API is offline. First verify the manifest's context endpoint/daemon, exact container ID, ownership labels and stopped state. Pin recovery reads to the verified recorded endpoint itself, not a context name that can be edited: `docker --host VERIFIED_RECORDED_ENDPOINT cp RECORDED_CONTAINER_ID:/home/user/work/result.txt -`. Construct the child environment with conflicting `DOCKER_CONTEXT`, `DOCKER_HOST` and Docker TLS selection variables removed, as the helper does. Capture its TAR bytes locally with a bounded host process rather than printing binary output. Inspect the archive and save only the single requested regular member to a new explicit workspace file, enforcing the same 50 MiB limit. Reject links, devices, absolute/traversing member paths and extra members; never use `extractall`, `-L`, a broad directory copy or overwrite an existing output. A failed or oversized recovery preserves the source container. The manager can implement this narrow extraction with standard Python `tarfile` and exclusive output creation; it is not a reason to restart arbitrary commands.

This helper's transaction cleanup is not an operating-system watchdog. If the agent itself is killed or Docker becomes unavailable, the next session must reconcile the exact recorded run. Report unresolved cleanup plainly.
