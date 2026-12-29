---
name: backup-recovery
description: "Use after data loss or corruption, or to prove a backup can restore files, uploads, orders and databases together. Choose a recovery point, test an isolated restore and check RPO/RTO. „Am șters fișiere. Cum fac o restaurare din backup?” Pair with proxmox for PBS datastore and restore procedures."
---

# Backup and disaster recovery

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

For Windows sources check ACLs and locked files. For Linux and macOS check ownership, symlinks, case sensitivity and extended attributes. Verify the restore using the target filesystem’s semantics, especially across platforms.

For a matching case, see [Prove recovery across systems with different restore points](references/advanced.md).

**A restore finishes with fewer usable files.** Before a cross-platform restore, compare the source name list under the destination's actual case and Unicode rules. Two distinct paths can map to one name. If so, preserve both under an isolated compatible target and record a reversible mapping before any cutover. Compare per-file size, content digest and effective access, then open a known file as the application identity.

The optional restore timing helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

For multiple data sources or parallel stages, [calculate the common recovery point and critical path](references/timing.md).

Start from what must be recovered. Define data, service, owner, acceptable data loss (RPO), restoration time (RTO), incident window, clock and availability of encryption keys. For a live incident protect current evidence and any writes after the candidate restore point.

1. Inventory required components and their consistency boundary. Include databases, logs for point-in-time recovery, uploads, configurations, identity, secrets dependencies and external state. For each, record latest completed job, usable recovery point, retention, fault domain, access and latest restore test.
2. Select the newest consistent point before the incident or corruption. Verify the base, all required increments and logs, checksums, key access and target compatibility. A later successful job may contain the same damage. Distinguish job completion time from data time.
3. Plan an isolated restore under a new identity. Disable outgoing notifications, payments, scheduled writes and production integrations. Confirm target separation, free space and credentials before starting. Never restore over the only good copy.
4. Follow [restore drill](references/drill.md) and verify application invariants. Require explicit cutover scope, write reconciliation and a fallback before directing production traffic.
5. Present a coverage matrix, measured recovery time, actual data gap and untested dependencies. Name each missed objective and the next test or remedy.

Example. At a 12:00 incident, a job finished at 11:55 from a consistent 11:20 snapshot. Without later replay the gap is 40 minutes. A 15-minute RPO is missed by 25 minutes. Include provisioning, replay, validation and cutover when estimating time to restored service.

[PostgreSQL continuous archiving and recovery targets](https://www.postgresql.org/docs/current/continuous-archiving.html)

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a recovery operator and an independent data consistency reviewer.
