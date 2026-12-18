# APIs, extensions and release engineering

## Select a supported surface

- Read-only integration — check [authentication](https://developers.whmcs.com/api/authentication/), permissions and version-specific parameters. Start with the narrowest query such as [GetInvoice](https://developers.whmcs.com/api-reference/getinvoice/), [GetTransactions](https://developers.whmcs.com/api-reference/gettransactions/) or [GetClientsProducts](https://developers.whmcs.com/api-reference/getclientsproducts/). Handle pagination and incomplete privileges. An HTTP success alone does not establish application success.
- In-process integration — use a supported [internal API](https://developers.whmcs.com/api/internal-api/) or [hook point](https://developers.whmcs.com/hooks-reference/). Check input types, execution timing, priority, expected return shape and what other extensions can change. Guard against re-entry and duplicated external effects. Avoid core edits and undocumented database coupling.
- Provisioning — implement the supported [module functions](https://developers.whmcs.com/provisioning-modules/supported-functions/) for the required lifecycle. Map stable local and remote IDs, preserve remote request references and use bounded timeouts. Record pending outcomes for reconciliation. A second attempt must inspect the first result.
- Payment callback — validate the provider's signature and replay controls using its supported library and required original payload. Check account, event type, amount, currency, invoice and transaction. Follow [WHMCS callback helpers](https://developers.whmcs.com/payment-gateways/callbacks/) for invoice and transaction checks. A duplicate lookup alone cannot prevent a concurrent race. Serialize the business operation or use an atomic uniqueness guarantee in module-owned state and reconcile interrupted updates.
- Logging — use [module logging](https://developers.whmcs.com/advanced/logging/) with an allowlist and redaction before storage. Exclude credentials, signatures, session data, raw payloads and customer details. Capture action, correlation ID, elapsed time, sanitized result and retry state.

## Test before release

Use isolated fixtures or a sanctioned test installation with live gateways, registrar actions, hosting calls, external mail, scheduled billing and outgoing webhooks disabled or replaced by sandbox endpoints. Verify that copied credentials and scheduled tasks cannot reach production. Include success, permission failure, duplicate request, concurrent callbacks, provider success plus local timeout, partial refund and out-of-order events. Assert final records and side-effect counts.

For an upgrade inventory WHMCS release, web and CLI PHP, loader, extensions, database, themes, custom paths, hooks, add-ons and vendor modules. Match the [upgrade guide](https://docs.whmcs.com/9-1/system/updates/updating-whmcs/) to the installed release. Secure a consistent database and file recovery set including required private configuration. Rehearse restore and compatibility in isolation.

Plan a bounded maintenance window and handle in-flight callbacks and queued work. Verify admin and client login, order flow, invoices, cron, provider connections, templates and logs without creating real transactions. Roll back code and database compatibly. Reconcile external effects since the restore point before resuming automation.
