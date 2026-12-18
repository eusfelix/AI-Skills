# Sender authentication and DNS

Use one legitimate message and the receiver's trusted Authentication-Results boundary. Ignore untrusted copies inserted before that boundary. Identify the connecting IP, EHLO, envelope MAIL FROM, visible From domain, DKIM signing domains and selectors, and the receiving system. Preserve the original message privately if later validation is needed. A redacted or reformatted copy may no longer verify.

## Compare the correct identifiers

| Mechanism | What to compare | Common false conclusion |
| --- | --- | --- |
| SPF | Receiver-observed source and the actual envelope sender domain. Check HELO handling for a null reverse-path. | A pass for a relay's domain automatically covers the visible From. |
| DKIM | Each reported signature result, d= signing domain, s= selector and effective selector DNS at signing time | One broken signature invalidates every other signature. |
| DMARC | Visible RFC5322.From domain against an authenticated and aligned identifier under the applicable alignment modes | Both raw checks passed, so DMARC must pass. |

An aligned SPF pass **or** one aligned DKIM pass can satisfy DMARC. Strict alignment requires identical domains. For relaxed alignment establish the applicable organizational domains using the receiver's supported policy discovery rules. Never assume the last two labels are enough. Keep a malformed From, unavailable evidence and a confirmed failure distinct.

Example. From is shop.example. MAIL FROM and a passing DKIM signature both use vendor.example. Both checks can pass for the vendor while neither aligns. If another valid signature uses d=shop.example, that signature can satisfy DMARC. Check the real provider's domain verification and delegated signing options before changing DNS.

## Derive the DNS questions

For an example message from shop.example with MAIL FROM bounce@returns.shop.example, DKIM d=shop.example and s=out1, collect these specific observations when authorized. Use existing DNS exports for offline requests.

| Question | Starting point | What it establishes |
| --- | --- | --- |
| Who receives replies addressed to shop.example? | MX at shop.example, then A/AAAA of each exchanger | Inbound route. Outbound mail may leave elsewhere. |
| Is the sending address authorized by SPF? | TXT at returns.shop.example, then the evaluated SPF mechanisms | Exact envelope policy. A policy at shop.example does not automatically cover its children. |
| Which key is expected? | TXT at out1._domainkey.shop.example, following any valid provider delegation | Published selector data. DNS presence alone cannot establish that the message verified. |
| Which alignment policy applies? | TXT at _dmarc.shop.example, then applicable policy discovery if absent | Domain policy, modes, reporting and inheritance. |
| Does the sending identity resolve consistently? | PTR of the actual outbound IP, then A/AAAA of the returned name | Forward-confirmed reverse mapping for that address family. |

In this example, strict SPF alignment fails even if the return domain authorizes the address. A valid signature from shop.example still aligns strictly. For a DNS change record the previous RRset, owner, TTL, desired response and rollback. Check whether the DNS interface appends the zone automatically. Recheck authoritative answers and affected caches separately.

## Inspect without guessing

1. Identify the authoritative zone and any delegation. Compare authoritative records with the affected resolver, including TTL, negative caching, stale nameservers and DNSSEC errors. Distinguish absent data from timeouts and SERVFAIL.
2. For SPF inspect one applicable policy per identity. Trace includes and redirects, actual IPv4/IPv6 sources, loops and the ten DNS-querying-term limit across nested evaluation. Distinguish TXT chunks of a single record from multiple policies. Avoid permissive catch-all records, blindly adding every relay or hard-coding changing provider ranges.
3. For DKIM verify the signing service actually used the expected selector, public TXT or vendor delegation and signing domain. Check body or header changes by footers, gateways and lists. Keep private keys out of conversations. For rotation publish and verify the new selector before switching and retain old public data for outstanding mail and caches.
4. For forwarding distinguish changed envelope sender and connecting IP from modifications that invalidate a signature. ARC can provide authenticated history to a receiver that trusts the intermediary. It does not force acceptance. Verify alignment after each relevant transformation.
5. For DMARC inventory all sending streams including ticketing, invoices and password resets. Review effective domain and subdomain policy, reporting permissions for external destinations, aggregate coverage and report privacy. Start with observation for a new rollout. Resolve legitimate failures before stronger enforcement. Do not weaken existing protection as a shortcut. Observe multiple sending cycles, including low-frequency services, and keep a rollback record.

Check current standards against the actual receiver's implementation, including differences from older reporting and discovery rules. DNS today cannot prove what a receiver saw days ago.

[SPF](https://www.rfc-editor.org/rfc/rfc7208.html) · [DKIM](https://www.rfc-editor.org/rfc/rfc6376.html) · [DMARC](https://www.rfc-editor.org/rfc/rfc9989.html) · [Trusted authentication results](https://www.rfc-editor.org/rfc/rfc8601.html) · [ARC](https://www.rfc-editor.org/rfc/rfc8617.html)
