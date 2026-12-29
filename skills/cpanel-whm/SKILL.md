---
name: cpanel-whm
description: "Use for hosting account or reseller administration in cPanel and WHM. Diagnose account transfer failures, limits, AutoSSL, PHP-FPM, DNS zones, mail routing and backups. „Nu se emite certificatul pentru un domeniu.” Pair with mail-server-management for Exim delivery. For orders and billing use whmcs."
---

# cPanel and WHM operations

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Start with the exact account, owner or reseller, domain, server, software build and intended effect. From Windows, Linux or macOS use the authorized panel, verified HTTPS API or existing SSH connection. Linux commands belong on the identified hosting server. For documentation or planning use supplied evidence only.

For a matching case, see [Trace split ownership after an account transfer](references/advanced.md).

**A PHP change appears to have no effect.** Compare the exact domain and document root, its assigned handler, effective web PHP version and active pool with the shell runtime. Use panel evidence or a bounded private diagnostic. Do not publish a configuration dump. If CLI and web differ, locate the owner of the domain-level override before changing a server-wide default. Recheck the affected path and one sibling domain.

Prefer an available panel view for inspection. Check feature access before considering any missing server-side component. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Find the control that owns the setting

| Request | Establish first | Guide |
| --- | --- | --- |
| Account missing, over quota, suspended or wrong package | Server assignment, username, primary and additional domains, owner, reseller scope and package | [Accounts and API](references/accounts.md) |
| One site returns 500/502/503 | Compare a healthy account, origin vhost, selected PHP version and pool | [Web and PHP](references/web-mail.md) |
| Wrong certificate or missing mail | Identify the real DNS authority, mail route, validation path or message ID | [DNS, AutoSSL and mail](references/web-mail.md) |
| Move a reseller, restore a site or change servers | Map external dependencies, writer ownership, recovery point and cutover sequence | [Transfers and recovery](references/transfer.md) |

Use cPanel for an account's own settings, WHM for delegated or server controls and `whmcs` for customer service, billing and module state. Identify external DNS, CDN, mail, database and backup owners. Editing a local zone cannot fix a different authoritative provider.

For consequential actions follow `safe-mode`. Use the [expert-team contract](references/expert-team.md) with a hosting administrator and a tenant-isolation and recovery reviewer. Verify that a setting applies to one domain, one account, a reseller or every tenant. Prefer supported panel or API changes over editing generated files. Capture prior effective values, recovery and expected service disruption first.

Example. WHMCS reports a failed creation but WHM already lists the username. Compare the intended server, owner, domain, account creation time and service association. An existing account may belong to a different customer. Do not retry creation, reset credentials or change ownership while the match is uncertain.

Report the affected tenant scope, evidence, minimal correction and independent verification of the customer's actual path. Check an unaffected tenant after shared changes. Use [cPanel documentation](https://docs.cpanel.net/) and the [developer portal](https://api.docs.cpanel.net/) as starting points. Check release filters, installed roles, feature lists, provider plugins and live settings before relying on any example.
