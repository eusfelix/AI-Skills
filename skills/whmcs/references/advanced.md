# Reconcile a paid invoice with partial provisioning

One invoice covers hosting and a domain. The gateway confirmed payment. Hosting exists remotely, the domain request timed out and the order still shows pending.

Build separate rows for payment transaction, invoice allocation, order review, each service, registrar request, module queue and notifications. Match stable internal IDs to provider references. Mask customer data. A paid invoice cannot prove all services were provisioned.

- Verify currency, amount, credits, prior callbacks and whether the same payment was already applied. Do not replay a callback to repair provisioning.
- Match the existing hosting account by ownership and intended package. Avoid another create call. Check whether a local state transition or association failed.
- Check the exact registrar request and any pending asynchronous operation. Domain availability alone cannot determine who submitted a registration or whether it is still processing.
- Respect manual review, fraud checks and pending scheduled jobs. Reconcile only the missing authorized transition.

Before closing verify provider ownership, service status, renewal dates, recurring charges and messages already sent. Report each unresolved item separately.
