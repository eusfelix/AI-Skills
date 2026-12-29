---
name: mail-server-management
description: "Use when emails are missing, bouncing, delayed or landing in spam or junk. Trace Exim, Postfix and Dovecot delivery, SMTP queues, IMAP, LMTP, TLS, migrations, Rspamd, SpamAssassin, reputation, blacklists, SPF, DKIM and DMARC. „Nu pleacă mailurile” or „ajung în spam la Gmail”. Pair with cpanel-whm for panel settings. Skip email rewriting."
---

# Mail server management and deliverability

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Use this skill for legitimate mail operations, inbound abuse control, outbound reputation and recovery. Start with one redacted delivery and one healthy comparison. For a planning or offline request use supplied evidence only. From Windows, Linux or macOS keep client observations distinct from the MTA, DNS owner, relay and mailbox host. Server commands belong in the authorized environment running the component.

For a matching case, see [Isolate intermittent rejection by outbound path](references/advanced.md).

**A recipient reports a missing accepted message.** Find which hop issued acceptance and whether it followed the end of message data. Track the per-recipient result through queue ID changes, forwarding, filtering, local delivery and mailbox rules. If the next hop accepted delivery, preserve its timestamp and response for a trace there. For local delivery compare the target mailbox and folder with the client's subscriptions. Avoid resending during diagnosis.

The optional DMARC report helper runs locally with Python 3.10+ and the standard library. If needed and unavailable, offer automatic setup with consent, then verify the helper locally. In read-only mode use the manual checks and disclose any limits.

## Follow one recipient

1. Identify direction, authentication context, UTC interval, affected tenant, sender stream, receiving provider and scope. Distinguish application submission, internet SMTP, local delivery and mailbox access. Detect Exim versus Postfix, Dovecot version, filters, relay, hosting panel and configuration owner.
2. Build the route from submission through each acceptance, queue ID, routing or relay decision, destination SMTP response, LMTP or local delivery, mailbox rules and client visibility. Track per-recipient results. Queue IDs can change across filters and hosts. Preserve the final enhanced status, response text and responding host.
3. Locate the first point where the expected outcome differs. A final SMTP 250 after message data establishes acceptance by that hop. It cannot prove inbox placement. A 250 at RCPT alone does not establish message acceptance.

| Signal | Focus |
| --- | --- |
| Missing mail, frozen or growing queue, 4xx or 5xx | [Exim and Postfix diagnosis](references/transport.md) |
| Login works but mail is missing, quota or Sieve failure | [Dovecot, IMAP and local delivery](references/mailbox.md) |
| Authentication passes but DMARC fails, domain migration or forwarding | [DNS, SPF, DKIM and DMARC](references/authentication.md) |
| Aggregate report, unexpected sender or policy rollout | [Offline report lab](references/reports.md) |
| Spam, blacklists, complaints, provider-specific rejection | [Filtering and reputation](references/reputation.md) |
| Design, upgrades, relay policy, TLS or disaster recovery | [Architecture and cutover](references/operations.md) |

Use `cpanel-whm` for panel-managed settings and `network-diagnostics` for lower-layer path faults. Follow `safe-mode` and the [expert-team contract](references/expert-team.md) with a mail operator and a separate reviewer of privacy, relay boundaries and recovery. A diagnosis does not authorize sending tests, exposing customer data to lookup sites, changing records, flushing queues or submitting delisting requests.

Example. A password reset reaches one provider and is deferred by another. Compare the outgoing IP and exact response for that stream. A receiving provider's rate deferral calls for a different investigation from local LMTP quota failure. Do not retry every queued message.

Report the last confirmed hop, affected recipients in aggregate, cause or next check, corrective action, evidence of delivery and remaining uncertainty. Preserve message privacy. Check installed manuals, overrides and current provider policy against the linked official guides before using commands or thresholds.
