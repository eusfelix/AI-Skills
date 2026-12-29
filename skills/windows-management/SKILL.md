---
name: windows-management
description: "Manage Windows 10, Windows 11 and Windows Server including Server Core. Diagnose sign-in, RDP, SMB shares, Group Policy (GPO), Active Directory, PowerShell, services, updates, storage and Hyper-V. „Nu mai merge accesul la foldere partajate.” For a connection failing across several platforms use network-diagnostics."
---

# Windows workstation and server management

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Cover Windows 10 and 11, Windows Server including Server Core, Desktop Experience and mixed-version estates. Detect the actual release and capabilities before selecting commands. A legacy host may lack newer cmdlets, policy support or servicing options. For documentation-only requests work from supplied evidence and do not connect to systems.

For a matching case, see [Diagnose a setting that returns after every refresh](references/advanced.md).

**A scheduled task succeeds only interactively.** Compare the task principal, logon type, working directory, executable path, architecture and effective share plus filesystem access. Mapped drives can be session-specific. Verify a permitted UNC path under the task identity and inspect the application's own result and output timestamp. Keep secrets out of arguments. Do not promote the task to administrator as a diagnostic shortcut.

Distinguish a missing local management module from a target feature or missing delegation. Check the actual PowerShell edition and available command first. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Start with scope and ownership

1. Identify workstation, target, local or remote session, account scope, exact edition, build, architecture, provisioning channel and role. Distinguish standalone, AD member, Entra joined, hybrid, domain controller, cluster member and hypervisor. Check the installed PowerShell edition and modules.
2. On Windows prefer the existing approved management path. From Linux or macOS use an already authorized remote session, management console or exported evidence. Windows cmdlets in these guides run on the intended Windows target with compatible modules. A local PowerShell installation alone does not provide Windows management providers.
3. Establish who manages the setting: local administrator, GPO, MDM, configuration manager, update policy or service owner. Use [baseline and remote access](references/baseline.md). Do not overwrite effective central policy with a local workaround.
4. Honor `safe-mode`. Apply the [expert-team contract](references/expert-team.md) with a Windows administrator and a reviewer of identity, availability and recovery. Confirm independent console access before a change that can disrupt the management path. Preserve evidence, relevant configuration and a tested recovery path.

| Symptom or request | First split | Reference |
| --- | --- | --- |
| Failed update, slow boot, service or application crash | Servicing phase, service dependency or resource pressure | [Servicing and performance](references/servicing.md) |
| Sign-in, GPO drift, DNS, permissions or RDP failure | User versus machine, resolver and policy scope | [Identity and connectivity](references/identity.md) |
| Shared storage, Hyper-V, file server or rolling maintenance | Ownership, resource dependencies and remaining capacity | [Server roles and fleet](references/server.md) |

Example. A service runs when launched by an administrator but fails after reboot. Compare the configured service identity, dependency timing, certificate access, working directory and network paths. A mapped drive available only to the interactive user may explain the failure. Do not grant local administrator rights to make the symptom disappear.

Verify the result under the original user or service identity. Report the exact scope, observed evidence, changed settings, pending restart, unresolved risk and recovery steps. Consult [Windows release health](https://learn.microsoft.com/en-us/windows/release-health/) and [Windows Server release information](https://learn.microsoft.com/en-us/windows-server/get-started/windows-server-release-info). Match edition, servicing branch, lifecycle and actual build. Treat documentation as a reference to check against local evidence.
