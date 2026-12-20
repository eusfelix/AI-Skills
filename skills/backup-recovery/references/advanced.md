# Prove recovery across systems with different restore points

Build a dependency ledger for the user journey: database, object store, queue, encryption material, identity and external provider. Record each consistent cutoff, available forward replay and irreversible downstream effects. Select a mutually recoverable state rather than independently choosing the newest copy.

Example. Orders are available to 11:58, attachments only to 11:40 and payment confirmations to 12:00. Restoring orders alone can create dangling references. A common timestamp is only a candidate. Confirm links using stable IDs and journal positions. Preserve newer paid orders for explicit reconciliation instead of silently discarding them.

Rehearse with outbound notifications, charges and worker consumption isolated. Check a record just before the cutoff, one immediately after, a deleted record and an attachment opened by the application. Measure time through usable service including dependency startup. Record unrecoverable objects separately from records awaiting reconciliation.
