# Follow the customer path

## Website and PHP

- Record domain, URL path, timestamp, status, proxy or CDN path and one comparison request. Confirm origin identity, SNI, vhost, document root and application owner before changing anything.
- **403 or wrong content.** Check domain mapping, index handling, filesystem ownership, access rules, application redirects and the correlated security event. Avoid global permission changes or disabling request protection.
- **500 after PHP upgrade.** Check the domain's effective web PHP version, inherited settings, handler, extensions, per-directory overrides and the matching PHP or application error. CLI PHP and scheduled jobs may use different binaries and INI files. Keep diagnostic pages private and temporary.
- **502/503 or intermittent timeouts.** Compare proxy errors, upstream socket, pool ownership, queue depth, process limits, memory pressure and slow downstream queries. Size worker limits from measured memory per worker and the host's aggregate budget across tenants. Adding workers can worsen memory pressure.
- Check [MultiPHP Manager](https://docs.cpanel.net/whm/software/multiphp-manager-for-whm/) and [EasyApache 4](https://docs.cpanel.net/whm/software/easyapache-4-interface/). Verify the handler and extensions for the selected PHP branch. A global default for future accounts may not change existing sites. Compare the affected site and one control after a scoped fix.

## DNS and certificates

1. Identify delegated nameservers, DNS cluster role and actual zone owner. Compare authoritative A/AAAA, CNAME, MX, CAA and relevant TXT values against recursive results and the intended change. Record TTL and DNSSEC dependencies. Keep a recoverable zone copy.
2. For certificate failures inspect the served chain and names with the intended SNI on each relevant endpoint. Separate CDN edge, origin certificate and panel service certificate. Verify IPv6 independently. One stale address can explain intermittent failures.
3. Inspect the [AutoSSL](https://docs.cpanel.net/whm/ssl-tls/manage-autossl/) provider, exclusions and exact validation error. Follow the actual HTTP or DNS validation path, including proxy redirects, access controls and CAA. Correct the cause before another issuance attempt. Avoid repeated issuance requests or replacing a working custom certificate on speculation.

## Mail

Trace one redacted message ID and timestamp using [Mail Delivery Reports](https://docs.cpanel.net/whm/email/mail-delivery-reports/). Distinguish SMTP rejection, temporary deferral, accepted delivery, forwarding, filtering and mailbox visibility. Check routing, mailbox quota, queue, remote response, SPF, DKIM signing and DMARC alignment as applicable. Avoid broad queue retries or sending test mail without authorized recipients.

Example. External inbound mail reaches the hosted mail provider, but local website mail lands on the old server. Compare local [Email Routing](https://docs.cpanel.net/cpanel/email/email-routing/) with public MX and the server's own zone. Automatic detection can rely on local zone data. Verify both local and external delivery paths after correction. Use [DNS Zone Manager](https://docs.cpanel.net/whm/dns-functions/dns-zone-manager/) only where it owns the effective zone.
