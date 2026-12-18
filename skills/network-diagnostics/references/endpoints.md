# Endpoint probes

Examples use documentation addresses/names. Substitute the user's known target; do not probe these examples. Check availability with command discovery/local help, then run only relevant rows. Preserve a baseline before considering changes. Do not install packages as an incidental diagnostic step.

## Windows PowerShell

| Question | Read-only observation |
|---|---|
| Interface/address/gateway/DNS? | `Get-NetIPConfiguration`; narrow `Get-NetAdapter` / `Get-NetIPInterface` to the affected interface |
| Which route and source are selected? | `Test-NetConnection -ComputerName 192.0.2.10 -DiagnoseRouting -InformationLevel Detailed` |
| Does the named TCP port connect? | `Test-NetConnection -ComputerName 192.0.2.10 -Port 443 -InformationLevel Detailed` |
| Local listener? | `Get-NetTCPConnection -State Listen -LocalPort 443` on the service host |
| Neighbor state? | `Get-NetNeighbor -InterfaceIndex 12` with the observed interface index |

The TCP and route-diagnostic switches are separate parameter sets. A route diagnostic with a constrained source/interface models selection; it does not prove that an application sent a real connection with that constraint. `Test-NetConnection` lacks a general connect-timeout option: enforce an outer process deadline and report cancellation as incomplete. ICMP failure does not imply TCP failure. [Microsoft Test-NetConnection](https://learn.microsoft.com/en-us/powershell/module/nettcpip/test-netconnection?view=windowsserver2025-ps)

Use `curl.exe` explicitly on Windows if curl is present; `curl` may resolve to a different PowerShell command. Inspect the app's actual proxy and trust configuration when its behavior differs from a CLI probe. Do not dump environment variables containing credentials.

## macOS

Use the actual Mac or a shell on the affected Mac. A Linux VM on that Mac has its own interfaces and resolver.

| Question | Read-only observation |
| --- | --- |
| Which interface is active? | `networksetup -listallhardwareports`, then `ifconfig en0` using the observed interface |
| Which gateway or VPN path wins? | `route -n get 192.0.2.10` and `route -n get -inet6 2001:db8::10`. Compare the selected interface with the expected tunnel |
| Which DNS scope applies? | `scutil --dns` and `dscacheutil -q host -a name app.example.test` |
| Which process listens? | `lsof -nP -iTCP:443 -sTCP:LISTEN` on the service host. Visibility depends on permissions |
| Does the service answer? | Use the bounded curl probe in [DNS and HTTP checks](dns-tls-http.md) against the intended hostname |

Check the local manual for available options. Redact internal addresses and domains when sharing results. Use the host tool's deadline instead of assuming GNU timeout is installed.

## Linux

Inspect `uname -r` and `/etc/os-release`, then narrow to relevant devices/services:

```sh
ip -brief address
ip -s link show dev eth0
ip route get 192.0.2.10
ip -6 route get 2001:db8::10
ss -lnt
```

Replace `eth0` with the discovered device. Listener address/family matters: loopback, wildcard and a specific address imply different reachability. Process ownership may require privileges; permission denial is not an absent listener. Inspect the correct network namespace/container. Host probes cannot establish a guest's path.

Neighbor state and interface counters are clues, not causes on their own. Compare counters before/after a controlled attempt. A packet counter can include unrelated traffic; a virtual link being UP does not establish physical carrier or upstream VLAN correctness.

Stop active throughput testing until there is a capacity question and a known cooperating peer. Bound any approved throughput test by duration, direction and rate; it can consume production bandwidth.
