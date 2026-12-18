---
name: software-engineering
description: Implement, debug, review or refactor software in an existing codebase while preserving contracts, handling regressions and verifying behavior. Use for repository changes and substantial design work; skip general coding explanations and simple snippets.
---

# Software engineering

1. Inspect project instructions, entry points, callers, existing tests and working-tree state. Identify the expected behavior and a reproducible failing case or concrete acceptance criterion. Preserve independent user edits.
2. Trace the behavior through the normal entry point. Identify affected interfaces, data, error paths and concurrency or retry assumptions. Choose the smallest coherent change and reuse existing logic that preserves the required behavior.
3. Implement in the authorized scope. Keep code readable, handle supported inputs and avoid unrelated formatting or configuration changes. For migrations, define forward and recovery behavior including pre-existing data.
4. Run relevant existing tests, compilation or static checks and focused regression tests where needed. Verify normal entry-point behavior and relevant failure cases. On failure, isolate the cause and rerun affected checks after fixing it.
5. Review the final diff and report changed behavior, evidence, remaining limitations and any migration/recovery decisions.

Use `safe-mode` for sensitive effects such as material overwrites, deployment, destructive migration or access changes, respecting the selected session mode and applicable authorization requirements. Use the [expert-team contract](references/expert-team.md) with an implementation specialist and independent regression/recovery reviewer.
