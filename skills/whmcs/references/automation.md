# Scheduled tasks, payment and domain reconciliation

## Is the task missing, delayed or failing?

- Compare scheduler invocation time, last recorded cron activity, last completed daily tasks, application time zone, automation window and maintenance history. Separate scheduler health from individual task completion.
- Check the configured executable, PHP CLI version, loaded INI, extensions, ionCube requirements, cron file path, permissions, lock state, concurrency and exit output. A web request working does not establish cron compatibility. Investigate duplicate scheduling after migrations.
- Identify the first failed task and the next pending effect. Review [cron status](https://docs.whmcs.com/8-13/system/automation/cron-tutorials/check-the-cron-job-status/) and [automation settings](https://docs.whmcs.com/9-2/system/automation/automation-settings/) for the applicable version. Do not force a full run as a diagnostic. It may capture payments, email customers, suspend or terminate services.

## Follow one invoice

1. Separate invoice totals, tax, discounts, credits, prior balance, partial payments, gateway fees, refunds and chargebacks. Compare like currencies and amounts at the right precision. Distinguish an authorization from a settled capture.
2. Match the gateway's actual transaction and merchant account with WHMCS transaction records and invoice allocations. Reconcile multiple transactions or services individually. Confirm what the webhook or callback recorded and what subsequent hooks changed.
3. For duplicate callbacks deduplicate the business effect using the canonical provider transaction and intended operation. Include retries with different event IDs, concurrent deliveries, late pending messages and partial reversals. Verify existing application effects before any retry.
4. Check the subscription at the provider separately from local recurring billing. Distinguish cancellation at term, immediate cancellation, refund, ending recurring collection and terminating a resource. Each has a different effective date and customer impact.

## Domain-specific checks

Compare registered domain and TLD, registrar account, remote order or renewal result, expiry, transfer status, local renewal period, next invoice date, due date, auto-renew flags and sync history. Consult [Domain Sync](https://docs.whmcs.com/9-2/system/automation/domain-sync-task/). A registrar expiry date and a billing due date can intentionally differ. A sync updates state according to configured rules and does not by itself prove a paid renewal took place.

Example. A renewal timed out but the registrar already extended the term. Verify the remote transaction and new expiry, reconcile the local record and check future billing. Do not buy another year to clear a pending status.
