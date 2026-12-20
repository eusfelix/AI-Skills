# Route a partial job without loading every helper

Request: “The deployment timed out after processing some targets. Tell me which ones still need work. Read only.”

- Start with the specialist that can interpret the deployment's target and job states. For an Ansible rollout use `ansible`. Bind the original inventory and run to the same revision.
- If the result list is truncated or the tool's scope is unclear, use `tool-use-discipline` to establish coverage. Pass along verified IDs, evidence sources and explicit gaps. Missing rows remain unknown.
- For interrupted effects use `error-recovery` to distinguish verified, pending, partial and uncertain results. A job marked failed can still have changed individual targets.
- Return the reconciliation and the next observation needed. The user's read-only limit excludes retrying anything.

If the initial report is complete, skip the pagination helper. If recovery is later authorized, recheck state and use `safe-mode` for consequential work. Return to the primary specialist once, without re-running routing at each handoff.
