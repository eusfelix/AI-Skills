---
name: billing-automation
description: "Trace duplicate invoices, missing payment callbacks, refunds and subscription renewals across providers. Reconcile events with actual charges and service activation. „Clientul a fost taxat de două ori la reînnoire” or „plata e confirmată, dar serviciul e inactiv”. For the WHMCS module queue or cron use whmcs."
---

# Billing and subscription automation

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Use a sandbox provider or offline fixtures on any OS. Preserve raw payload bytes across transports. Avoid shell pipelines that re-encode JSON, change line endings or convert identifiers to numbers.

For a matching case, see [Reconcile split payments, reversals and late events](references/advanced.md).

**A refund arrives before its capture.** Group finalized movements by stable provider operation ID within one account, currency and invoice. Hold unmatched reversals until their parent capture is proven. Compare each refund with all earlier refunds on that capture. For sanitized fixtures, [reconcile minor units offline](references/ledger.md). A balanced total alone cannot establish entitlement or authorize a refund.

The optional ledger reconciliation helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

Identify environment, tenant, currency, billing period and the authoritative system for invoice, settlement and entitlement. Use redacted identifiers. Start from the requested symptom and preserve source records.

1. Trace invoice → attempt → provider transaction → captured or settled amount → internal ledger → provisioning action. Record event time and processing time separately. One invoice can have multiple attempts, partial payments, refunds and chargebacks.
2. Reconcile amounts in the correct currency precision. Compare gross, fees, tax, allocations, net and outstanding amounts on their respective bases. Separate pending, failed, captured, refunded and disputed states. Never infer payment from a browser redirect.
3. For callbacks verify authenticity with the provider's supported library and configured endpoint. Handle duplicates and out-of-order events. Use durable uniqueness scoped by provider, account and event ID, plus a business-level key for each provisioning effect. Two different events can describe one payment.
4. Commit deduplication, state transition and a durable outbox entry together where supported. Acknowledge per provider contract after durable acceptance. Workers must reconcile uncertain remote results before retrying. Record failures for bounded retry and review. Keep an audit trail.
5. Exercise a sandbox or synthetic fixture with duplicate, reordered, missing, partial and reversal cases. Compare ledger totals and count actual side effects. Keep live charges, refunds, customer messages and service suspension inside the exact authorized scope.

Example. A captured payment arrives twice under different event IDs, then a late pending event arrives. Match the same transaction, verify provider state, preserve one valid allocation and check for exactly one entitlement. Investigate any duplicate before issuing a compensating transaction.

Return a discrepancy table with evidence, proposed correction, affected parties, verification and outstanding decisions. Use current provider documentation for status definitions and retry semantics.

[Stripe webhook delivery, retries and duplicate events](https://docs.stripe.com/webhooks)

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a billing systems engineer and an independent ledger and side-effect reviewer.
