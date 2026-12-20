# Trace a site that works in only one client

Compare two clients at the same time using the same hostname and harmless request. Record network, VPN, application proxy, resolver path, A and AAAA results, chosen peer, connection outcome, certificate identity and HTTP status. Keep proxy credentials private.

1. Different answers can be intentional split DNS or CDN placement. Check the resolver the failing application actually uses, including managed browser settings.
2. Same answers, different peer. Separate IPv4 and IPv6 connection results for the same service where authorized. A quick fallback in one client may hide failure of the first family.
3. Same peer, different TLS outcome. Compare server name, certificate chain, trust source and time. A bare IP request changes hostname validation.
4. Same TLS result, different HTTP behavior. Compare redirect destination, authentication state and proxy headers without exporting private values.

Change one variable per check. Preserve the normal hostname and security checks. Validate recovery with the original failing application using its normal resolver, proxy and address selection.
