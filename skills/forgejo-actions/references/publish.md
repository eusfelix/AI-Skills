# Trusted publication

- Distinguish testing contributed code from publishing trusted code. Keep untrusted PR jobs isolated from write tokens, deployment credentials, privileged runners and writable release caches. Treat titles, branch names and artifact names as data. Use reviewed action sources and pin immutable revisions where feasible.
- Require the intended trusted event and exact eligible branch at the publishing step. Check the repository token's effective scope and branch policy. Separate submission of a PR from direct pushes when required.
- Generate into a clean staging area. Validate structure and compare expected outputs with the actual staged file list. An independent check of a committed catalog runs before regeneration if CI is supposed to reject stale input. A check after build proves consistency of the new files.
- If the output is identical, exit successfully without a commit. If the remote advanced, rebuild from the new trusted revision. A stale artifact from an older job must never replace a newer release. Bound retries and inspect history after ambiguous pushes.
- Exercise a fork/PR path with inert fixtures, a trusted update and a no-op rebuild. Check the published hash or manifest at the intended destination. Record the last working revision and how a rollback will regenerate its outputs.
