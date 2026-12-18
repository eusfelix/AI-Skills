# Spam, blocklists and responsible delivery

## Inbound filtering and abuse response

- Trace a false positive through the actual filter chain. Record action, rule symbols, scores, thresholds, authentication, reputation source, tenant overrides and quarantine location. Differentiate SMTP rejection from accept-and-filter. Inspect why a rule fired before changing it.
- For Rspamd or SpamAssassin compare the relevant instance, local overrides and version. Check DNS errors, scanner timeouts, stale databases, training quality and duplicated filtering. Compare reviewed legitimate and abusive samples privately. Change one narrow rule at a time with an expiry and false-negative check. Avoid global bypasses and trusting a visible From address alone.
- For sudden outbound volume correlate authenticated identity, local application or website, tenant, sending IP and time window. Preserve redacted evidence. Distinguish compromised accounts, web forms, runaway jobs, forwarding loops and a legitimate campaign. Use scoped authorized containment, repair the origin and verify recurrence stops. Do not expose credentials or destroy the queue as a first response.

## Blocklist decision

1. Extract the exact list operator, rejection text, object type, timestamp and actual outgoing address. Distinguish IPv4, IPv6, domain or URL reputation, a provider's private decision and a shared relay. A website IP may be unrelated to mail egress.
2. Check the named operator's official status and return-code guidance. For Spamhaus start with the [reputation checker](https://check.spamhaus.org/) and [DNSBL usage rules](https://check.spamhaus.org/faqs/dnsbl-usage/). Resolver restrictions, quota or query errors are not positive listings. Do not send customer headers or private names to third-party tools.
3. Match the listing with affected mail and time. A policy designation on an address range can require an appropriate authenticated submission service. For shared infrastructure coordinate with the actual address owner. Correct abuse, account, DNS or routing problems before a delisting request. Never rotate infrastructure to evade filtering.
4. When expressly authorized, use the operator's process with evidence of remediation. Record the request and verify the outcome separately. Removal cannot guarantee inbox placement.

## Outbound deliverability

Compare delivery by recipient provider, tenant and transactional versus subscribed marketing stream. Use a consistent interval and denominator. Track unique intended recipients, permanent bounces, transient failures, complaints, unsubscribes and provider-specific acceptance separately. Do not count retries as new recipients. Respect consent, suppression and valid opt-outs.

Check actual egress IP and reverse DNS, forward resolution of the PTR hostname, EHLO identity, TLS, authentication alignment, recipient hygiene and complaint history. Check both IP families. Verify current provider rules for bulk thresholds, alignment, one-click unsubscribe and which messages qualify. Treat a provider-specific issue separately from universal rejection. No configuration can promise inbox placement.

[Gmail](https://support.google.com/mail/answer/81126) · [Yahoo](https://senders.yahooinc.com/best-practices/) · [Outlook](https://techcommunity.microsoft.com/blog/microsoftthreatprotectionblog/strengthening-email-ecosystem-outlook%E2%80%99s-new-requirements-for-high%E2%80%90volume-senders/4399730) · [One-click unsubscribe](https://www.rfc-editor.org/rfc/rfc8058.html) · [Rspamd actions](https://docs.rspamd.com/configuration/metrics/)
