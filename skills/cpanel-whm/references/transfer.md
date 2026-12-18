# Tenant move and restore procedure

## Prepare

- Map account and reseller hierarchy, package and feature limits, username conflicts, IP assignments, domain ownership, DNS authority and DNSSEC, document roots, PHP versions and extensions, databases and grants, remote services, mail routing, filters, certificates, cron, queues, external allowlists, backups and billing linkage.
- Verify source and destination build compatibility and access, filesystem headroom and inodes for archive, working copies and restored files. Compare actual content, account counts and exclusions with [backup configuration](https://docs.cpanel.net/whm/backup/backup-configuration/). Check external backup access independently of the source server.
- Review [Transfer Tool](https://docs.cpanel.net/whm/transfers/transfer-tool/) behavior for the installed versions. Inspect Live Transfer, DNS adjustments, mail routing, source suspension or proxying and overwrite options explicitly. Plan for externally hosted DNS and delayed client caches. Never assume a transfer leaves the source untouched.

## Cut over in controlled groups

1. Pilot a low-impact but representative tenant. Record start, session ID, warnings and per-component results. Avoid competing account creation or suspension by billing automation.
2. Define one active writer for database changes, uploads, mail and background jobs. Decide when to pause, synchronize final deltas and resume each. Test the destination privately with correct host and TLS identity before changing public routing. Prevent duplicate messages, payments and cron jobs.
3. Validate application login, a permitted transaction, database consistency, scheduled jobs, certificate, quota and email paths. Compare source and destination message queues. Verify external DNS and any integrations independently.
4. Update the confirmed billing server association only in scope. Verify future management addresses the new account without triggering duplicate provisioning. Keep the old site recoverable for the agreed interval. Confirm no writes or mail still reach it before approved retirement.

## Failure and restoration

Use [Backup Restoration](https://docs.cpanel.net/whm/backup/backup-restoration/) to check exact supported restore choices. Prefer isolated verification. Explicitly identify what will be overwritten and what the backup omits. Inspect account, database, mail and DNS results separately. Preserve newer data and reconcile post-cutover writes before reverting traffic. Switching DNS back alone cannot reverse writes. Document the latest recovered transaction and remaining data gap.
