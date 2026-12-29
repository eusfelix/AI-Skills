---
name: wordpress
description: "Administer, audit, repair and upgrade WordPress and WooCommerce. Diagnose wp-admin lockouts, critical errors, failed updates, plugin conflicts, themes, WP-CLI, multisite, migrations and known vulnerability patches. „Repară eroarea critică după actualizarea unui plugin”, „audit de securitate WordPress”. For proxy or PHP-FPM outages use web-hosting. For FTP transfers pair with ftp."
---

# WordPress operations

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Start with the exact installation, user-visible symptom, last known good state and last change. A dashboard, a filesystem tree and a database can belong to three different sites. Match the domain, document root, site URL, table prefix and multisite blog before touching state. Use aliases for sensitive identifiers.

**A rollback can rewind customer activity.** Separate code, schema, uploads, scheduled actions and orders written after the restore point. On a private copy test whether the previous plugin works against the current schema. If it does, prefer the narrow reversible correction. Otherwise plan a compatible forward fix or a reconciled restore. Check order counts, newest IDs and pending actions with outbound mail and payments disabled in the copy.

Use an available administrative view for inspection when WP-CLI is absent. The offline patch checker requires Python 3.10+ on the controller only. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Pick the shortest useful path

| Request or first observation | Next step |
| --- | --- |
| Health check or periodic maintenance | Build the inventory below. Separate observed faults, unsupported components and unknowns |
| Critical error after an update, white screen, loop or database error | [Isolate the first failed layer](references/repair.md) before changing several components |
| Known security advisory, missing patch or integrity concern | [Review published advisories and remediation evidence](references/security.md). For credible compromise prioritize incident handling |
| Core, PHP, theme, plugin, WooCommerce or network upgrade | [Rehearse a compatible release and rollback](references/release.md) |
| Domain move, staging clone, mixed URLs | Follow the relocation procedure in the release guide |
| Only file access remains | Use the file-only branch of the repair guide with `ftp`. File transfer cannot establish database consistency |
| Slow admin or pages | Separate cached and uncached paths, PHP time, queries, external services and queue backlog. Use `performance-engineering` for matched measurements |

## Establish the access boundary

- For audit-only work, stay read-only. Work from supplied evidence when instructed. Do not equate an access method with permission to change production.
- Distinguish managed WordPress, network administration, site admin, shell, hosting panel and file-only permissions. Check whether a provider or deployment pipeline owns updates, caches or configuration. Avoid fighting that owner.
- On Windows, macOS or Linux use the available authorized client. Run WP-CLI only in the verified installation environment with the intended PHP binary and site account. A local shell and the web PHP runtime may differ. Inspect the installed command's help before relying on an option. Avoid elevated execution. Some commands bootstrap site code and external calls. Use isolated evidence for an untrusted site.
- For consequential work use `safe-mode`, existing scope and the [expert-team contract](references/expert-team.md). Have one specialist assess the application change and a second check data integrity, rollback and authority. Reuse the team.

## Audit in order

1. Capture the incident time and timezone. Compare an affected route with a control, origin with edge where permitted, guest with authorized signed-in view. Preserve redacted errors, request IDs and versions before clearing caches.
2. Collect core release and locale, PHP web and CLI versions, database engine, available extensions, disk and inode headroom, plugin and theme versions and activation scope. Include parent/child themes, custom code, must-use plugins, drop-ins and host-managed overrides.
3. Review Site Health, HTTPS and redirects, update policy, backups and last restore proof. Inspect privileged account ownership, inactive components, scheduled work, loopback dependencies, REST availability, outgoing mail and cache separation. Avoid exposing configuration secrets or personal records.
4. For maintenance, rank each finding by observed user impact, urgency, confidence and reversibility. Record the evidence, minimum change, validation and fallback. Separate urgent containment from planned housekeeping. No automatic mass cleanup or bulk database changes.
5. Before changes verify a matched restore point for database, content, uploads, private configuration and deployment version. Account for new orders, posts, registrations and jobs since that point. Pair with `backup-recovery` when restore viability is unclear.

## Close the loop

Compare the original failure and a working control. Check a fresh page, protected admin action, media, permalinks, scheduled work and the affected business journey. Use staging or a sandbox for side effects. Inspect new errors and confirm temporary files or diagnostics were removed. Report the exact scope, before/after evidence, untested paths and next action. Never claim a site is clean solely from a checksum or green status.
