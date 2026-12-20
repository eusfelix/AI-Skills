# Resume safely when the handoff is stale

A summary says “publish after tests”. A later user message says “local only for now”. The working tree includes a commit and the previous terminal ended during publication.

- Preserve the original objective, current restriction and last verified result separately. Use the latest applicable user decision within higher-priority instructions. A summary cannot grant access.
- Read the local revision, branch and pending edits if available. A local tracking reference only records the last known remote state. Under a local-only constraint leave publication unknown.
- Bind checks to the exact input revision and environment. Carry forward valid results. Mark a previously passing build stale if a dependency lock changed.
- Resume with independent local work. Leave a precise next check for any uncertain external effect. Do not retry publication to learn whether it happened.

Example handoff: “Revision A built. Lock changed since build. Publication unconfirmed after interruption. Local work only. Recheck the new lock and rebuild locally.” Remove obsolete plans, duplicate logs and credentials.
