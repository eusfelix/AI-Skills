# Plan for failure before changes

## Match the test to the action

1. Read the actual command, wrapper and effective configuration when authorized. Identify environment overrides, default profiles, implicit plugins and any target selected by current context. Validate the installed subcommand's parameter meanings, including units, negations, repeated flags and what happens when values are absent.
2. Select the least invasive reliable test. Start with static inspection. Use a trusted parser for grammar, a vendor validator for configuration, and a scoped preview for affected resources. Record the exact revision and target identity each check covered. A validator can still read files, contact services, execute hooks or expose secrets.
3. For a changing operation identify the previous state, recovery artifact, restore procedure, owner, acceptable disruption and abort signal. If rollback cannot reverse the effect, state what reconciliation or forward recovery would require. Never claim a backup is restorable without evidence.
4. Bind the execution to the checked inputs. Recheck resource identity and generation immediately before the action. If another writer can change the target, prefer conditional updates or a supported lock. Revalidate after drift. A stale preview cannot authorize the new scope.

## Choose the critical check

| Operation | Block on | Verify afterward |
| --- | --- | --- |
| Network, SSH, VPN or firewall | No proven alternate access or recovery route when management connectivity is at risk | New independent connection from the intended network before closing the original session |
| Service reload or reboot | Wrong service manager, config path, node identity or insufficient spare capacity | Effective revision, processes, logs, health and a representative client request |
| Disk, partition or storage | Device name alone, unknown mounts, backing relationships, replicas or owners | Stable ID, layout, expected mounts, integrity and application visibility |
| Fleet automation | Inventory drift, unmatched groups, delegated actions or unexpected fan-out | Per-target results including unreachable, skipped and failed nodes before increasing batch size |
| Data migration or synchronization | Source and destination reversed, implicit deletion, live writers or inconsistent backup | Keys, counts, duplicates, representative values and new writes |
| External submission | Unknown prior outcome, wrong tenant or duplicate business event | Authoritative operation ID and final state before any retry |

## Preview limitations

PowerShell WhatIf applies only where the actual command implements the relevant behavior. A flag named dry-run can leave earlier shell actions and wrapper hooks live. [Ansible check mode](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html) depends on module support and task overrides. Diff output may contain secrets. A skipped task supplies no proof of its eventual effect.

## Failure branches

- **Partial batch.** Freeze expansion. Classify each target as verified, failed, untouched or unknown. Reconcile changes already committed and retry only eligible items.
- **Connection lost.** Treat the write as uncertain. Inspect existing job state or an authorized independent observation. Avoid repeating a non-idempotent operation.
- **Exit zero, wrong state.** Check wrapper behavior, selected context, cached views, deferred jobs and ignored errors. Keep the claim unverified until the intended effect is observable.
- **Unclear authorization.** Continue independent safe review. Ask only for the missing material decision. Do not invent a blanket approval requirement.
