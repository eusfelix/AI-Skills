---
name: whmcs
description: "Use when a WHMCS order is paid but hosting provisioning fails, the module queue times out or cron misses a renewal. Inspect invoices, payments, domains, upgrades, API hooks and modules. „Factura e plătită dar contul de găzduire nu s-a creat.” Pair with cpanel-whm for the target server or billing-automation for cross-provider reconciliation."
---

# WHMCS operations and development

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Start with the exact request, release, environment, client and affected records. Work from redacted evidence for planning. From Windows, Linux or macOS an authorized operator can use the admin UI or verified HTTPS API. Run PHP and cron checks only in the identified application environment. The workstation's PHP version cannot establish the web or cron runtime.

For a matching case, see [Reconcile a paid invoice with partial provisioning](references/advanced.md).

**A recurring service is invoiced twice.** Map both invoice lines to service ID, covered period, order, automation run and any manual action. Distinguish two invoice records from two settled provider transactions. Check credits, cancellations and next due date before proposing a correction. For a sandbox replay prove the next cycle creates one intended line without disturbing the current entitlement.

## Build a timeline before touching state

Map client → order and line → service, add-on or domain → invoice item → transaction or credit → module action → actual provider resource. Record timestamps with time zone, currency, identifiers, last result and evidence gaps. Keep separate rows when a single invoice covers multiple services. Never join solely by email or domain name.

| Symptom | First decision | Procedure |
| --- | --- | --- |
| Paid invoice but service pending | Was provisioning due, submitted and actually completed remotely? | [Provisioning and WHM integration](references/provisioning.md) |
| Missing renewals, suspension or unexpected charges | Which scheduled task, status rule or exception applied? | [Automation and billing](references/automation.md) |
| Domain charged but still expiring | Separate registrar action from payment, expiry sync and local due date | [Automation and billing](references/automation.md) |
| Extension, hook, API integration or upgrade | Identify supported interfaces and side effects under replay | [Development and upgrades](references/development.md) |

Use `cpanel-whm` for the hosting account itself and `billing-automation` for cross-provider reconciliation. Apply `safe-mode` to consequential actions and follow the [expert-team contract](references/expert-team.md) with a WHMCS operator and an independent reviewer of customer, payment and provisioning effects. Changes to invoice state, module commands, cron runs and hooks can trigger messages or real services. Do not repair state with direct database edits.

Example. A create request timed out. Before retrying, verify whether the provider already created the account. A successful remote creation with a failed local update calls for reconciliation. Blind retry can create another billable resource.

Conclude with confirmed events, discrepancies, recommended action per record, expected side effects, actual verification and any customer impact. Start with [WHMCS documentation](https://docs.whmcs.com/) and the [developer portal](https://developers.whmcs.com/). Match versioned examples to the installed release, custom modules, settings and logs.
