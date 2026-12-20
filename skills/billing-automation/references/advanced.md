# Reconcile split payments, reversals and late events

Separate invoice, payment intent, capture, refund, dispute, settlement and provisioning IDs. Use one ledger per currency. Link provider events to the underlying operation before summing. A new webhook delivery ID can describe an existing capture.

Example in minor units. One invoice for 10,000 has captures of 6,000 and 4,000. The second capture is delivered twice. A confirmed refund of 1,500 leaves 8,500 in net captured funds before fees. An open dispute is a separate exposure. Do not book a second refund from the notification or infer service suspension from this arithmetic.

For out-of-order events reconstruct provider state, ledger entries, account credit and entitlement separately. Verify whether funds are pending or settled. Reconcile unmatched rows with timestamps and ownership. Never use another payment attempt to resolve a bookkeeping discrepancy.
