# Design, change and restore a mail system

## Build the service map

Draw each role before writing configuration. Map inbound MX → recipient validation → filtering → local mailbox or downstream route. Map authenticated submission → sender authorization → policy and signing → relay or direct delivery. Map IMAP access, identity backend, mailbox storage and backups separately. Identify the real configuration owner including hosting panels, containers and configuration management.

- Separate public MX on SMTP port 25 from authenticated submission, typically 587 with STARTTLS or 465 with implicit TLS. Verify client expectations and certificate names. Check IMAP over TLS and whether legacy access is actually needed. Avoid forcing an incompatible transport policy on every internet sender.
- Restrict relaying to explicitly authorized identities and networks. Validate the desired matrix in an isolated fixture: inbound for a valid local recipient, invalid recipient handling, authenticated sender with a permitted identity and denial of unauthenticated external-to-external relay. Do not test by relaying messages through third parties.
- For Postfix review service-specific overrides, address classes, relay restrictions, maps and policy order. For Exim distinguish SMTP ACL decisions from router and transport selection. In cPanel use supported [Exim Configuration Manager](https://docs.cpanel.net/whm/service-configuration/exim-configuration-manager/) controls. A syntax-valid config can still route mail incorrectly.
- Check every MX including backups for policy consistency, loops, stale routes and recipient handling. Confirm TLS names, chain and renewal on each endpoint. For MTA-STS review policy host, MX matching, cache duration and TLS reports before enforcing. DANE requires a working DNSSEC trust path and coordinated TLSA and certificate rollover. Do not disable verification to hide failures.

## Change and recovery

1. Capture redacted effective values, prior files and generated map sources, version-compatible validation, restart impact, active sessions, queue age and rollback trigger. Back up mailbox data, subscriptions, filters, identity mappings, aliases, DKIM and TLS key recovery materials securely and separately. Never include secrets in the skill or report.
2. Rehearse on isolated test domains with external sending disabled. Check an authorized synthetic recipient per route, alias, authentication and filtering behavior, a failure case and mailbox retrieval. Record which parts were simulated.
3. For a move account for cached DNS, old MX queues, remote retries and deliveries during transition. Establish one authoritative writable mailbox location per account, deliberate old-server routing and a final delta. Avoid a circular relay or competing writers. Keep old data until reconciliation is complete.
4. After an approved change verify effective config, listeners, logs, certificate and delivery through the original affected path. Match confirmed queue progress with recipient outcomes. Reverting DNS alone cannot recover messages accepted at the new host. Reconcile both sides before rollback.

[Submission TLS](https://www.rfc-editor.org/rfc/rfc8314.html) · [Postfix relay controls](https://www.postfix.org/SMTPD_ACCESS_README.html) · [MTA-STS](https://www.rfc-editor.org/rfc/rfc8461.html) · [TLS reports](https://www.rfc-editor.org/rfc/rfc8460.html) · [DANE for SMTP](https://www.rfc-editor.org/rfc/rfc7672.html)
