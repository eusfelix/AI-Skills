---
name: ansible
description: "Use Ansible to apply the same configuration to many Linux hosts. Plan inventory groups, playbooks, roles, handlers, idempotent runs and rolling batches. Diagnose unreachable hosts or drift. „Vreau aceeași configurație pe 30 de servere, în loturi.” For maintenance windows and service capacity use server-management."
---

# Ansible fleet automation

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Translate the request into desired state, exact inventory, allowed hosts, permitted restarts and a service-level acceptance test. For a playbook-only request deliver the files and verification steps. Live execution requires the appropriate target and change scope.

For a matching case, see [Detect false convergence and partial rollouts](references/advanced.md).

**A canary succeeds but the shared action repeats.** Draw the execution map for one batch first. Count selected hosts, actual delegates and shared resources. A delegated operation can still be scheduled by multiple hosts. For a one-time migration across batches, isolate an explicit singleton phase with a version guard and verify the resulting schema before resuming the fleet. Test a retry after the first batch and count real effects in the fixture.

Check the controller's Ansible version and required collections there. A missing controller collection and a target missing its interpreter are separate changes. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Select the right hosts

1. Use a supported control environment such as Linux or macOS with compatible Python. From Windows use a configured WSL distribution, approved execution image or remote Linux controller. Use paths, SSH configuration and inventory visible to that controller. See [controller requirements](https://docs.ansible.com/projects/ansible/latest/installation_guide/intro_installation.html). Check `ansible --version` for the controller, Python and effective config file. Check required collections, OS families, managed Python and privilege escalation needs. Inspect trusted playbooks, plugins, inventory scripts and includes before executing them.
2. Keep environments in separate inventories. Put shared defaults in group_vars, real exceptions in host_vars and secrets in Vault or the existing secret manager. Avoid exposing decrypted data in diffs, log output and extra vars. Scope become to tasks requiring it. Keep SSH host verification active.
3. Resolve the inventory and the exact play + limit combination. Use [targeting and failure checks](references/operations.md). Stop on empty, unexpected or duplicate physical targets. A limit narrows the play's matched hosts. Audit delegate_to, local actions, dynamic groups, external APIs and handlers separately.

## Make the run repeatable

- Prefer fully qualified modules and explicit desired state. Use templates with application validation, quoted modes and change-triggered handlers. Preserve managed ownership and avoid changing unrelated keys. Split OS-specific package and service mappings from common tasks.
- For a command, specify what proves change, failure and safe replay. A successful exit alone cannot demonstrate idempotence. Keep inspection tasks read-only. Verify handler effects after they run.
- Run syntax and target checks, then a supported check-mode preview on a named canary. Review tasks that skip simulation or force live execution. Use diff only on reviewed non-sensitive content.
- Apply the authorized canary, validate its real service and repeat to check convergence. Expand with serial batches sized by redundancy. Stop on lost access, failed health checks or unexpected drift. Record each batch and recovery state.
- Compare the original target list with ok, changed, failed, unreachable, skipped and never-started hosts. Report actual service health and the second-run result. Reconcile partially changed hosts before resuming.

Practice on the bundled [local inventory](examples/inventory.yml) and [playbook](examples/site.yml) using the [lab instructions](references/operations.md). These aliases all run locally. Use a real isolated test environment to verify SSH, privilege and service behavior.

[Ansible execution strategies](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_strategies.html) · [Check mode](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_checkmode.html)

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with an Ansible operator and an independent inventory, access and recovery reviewer.
