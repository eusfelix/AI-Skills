# DNS, TCP, TLS and HTTP

## DNS branch

Compare the affected application's result with the OS resolver, then inspect configured per-interface/VPN DNS and search domains. Browser secure DNS, application caches, hosts files and split DNS can produce different answers. Record A/AAAA answers, response code, resolver and time; NXDOMAIN, SERVFAIL and timeout imply different investigation paths. Do not flush caches before preserving the discrepant result.

On Windows, query the actual name and type, then optionally the configured resolver directly:

```powershell
Resolve-DnsName -Name app.example.test -Type A -DnsOnly
Resolve-DnsName -Name app.example.test -Type AAAA -DnsOnly
Resolve-DnsName -Name app.example.test -Type A -Server 192.0.2.53 -DnsOnly
```

A direct-server answer does not reproduce every application resolver path. Do not send private names to a public resolver as a default test. [Microsoft Resolve-DnsName](https://learn.microsoft.com/en-us/powershell/module/dnsclient/resolve-dnsname?view=windowsserver2025-ps)

On Linux, start with `getent ahosts app.example.test` for the configured NSS path. If installed and in use, inspect `resolvectl status` and `resolvectl query`; otherwise identify the actual resolver manager. `dig` against one server tests DNS protocol behavior, not the whole application lookup path. Examine `/etc/resolv.conf` ownership/symlink before proposing persistent edits.

On macOS compare `dscacheutil -q host -a name app.example.test` with scoped resolvers in `scutil --dns` and the affected application's behavior. A direct `dig` query may miss VPN-specific resolver selection.

## Keep name and address separate

Use a harmless known resource. Preserve the URL hostname while pinning an address to separate DNS/address selection from TLS and virtual hosting:

```sh
curl --connect-timeout 5 --max-time 15 --output /dev/null --write-out 'remote=%{remote_ip} http=%{http_code} dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} total=%{time_total}\n' --resolve 'app.example.test:443:192.0.2.10' 'https://app.example.test/health'
```

On Windows use `curl.exe` and `--output NUL`. Read the exit status and HTTP status separately. Compare `-4` and `-6` when both families exist. Timing fields are cumulative milestones, not independent phase durations; proxies, redirects and connection reuse complicate interpretation. Do not bypass a required proxy silently: identify the path actually tested. `--resolve` on a direct origin connection retains the URL hostname for TLS; proxy resolution may differ. Do not use insecure certificate bypass as a repair. [curl manual](https://curl.se/docs/manpage.html)

TCP success establishes a transport connection only. TLS failure needs hostname/SNI, certificate chain/trust, validity period and system clock evidence. An HTTP error response establishes that some HTTP peer answered; identify whether it was the origin, gateway or proxy. HEAD can behave differently from GET. Avoid verbose traces or response headers containing tokens, cookies or credentials; collect only what resolves the hypothesis.

When ping succeeds but the service fails, test its exact port and listener. When TCP is reset, identify which vantage point observed it rather than assuming the destination rejected it. Timeouts can arise from drops, path failure, overload or a silent peer; identify the boundary before blaming a firewall.
