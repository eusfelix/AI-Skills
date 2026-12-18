# Version-aware commands and diagnostic probes

## Small read-only baseline

Put only relevant known-good commands in an `@file` to reduce SSH handshakes:

```routeros
/system identity print
/system resource print
/system package print
/interface print detail
/ip address print detail
/ip route print detail
```

Probe an uncertain menu/parameter one command at a time. Use `/system resource print` or `:put [/system resource get version]`; a bare `get` is not necessarily printed. A wrapper transport exit of zero is not proof of semantic success: inspect RouterOS error text and read back expected state. Do not batch dependent writes in a file whose execution may continue after a CLI error.

## Compatibility facts

| Area | Decision that matters |
|---|---|
| Bridge VLAN | Bridge VLAN filtering exists in both modern v6 (6.41+) and v7. Switch-chip/offload behavior depends on board/chip/version. Never prescribe a v6/v7-only split. Preserve CPU/management VLAN membership before enabling filtering. |
| Policy routing | v6 commonly uses routing marks and `/ip route rule`; v7 has `/routing table` and `/routing rule`. Confirm table existence, `fib`, route scope and next-hop resolution. |
| BGP/OSPF | v6 and v7 configuration models differ substantially. Inspect instances, connections/templates, filters and installed packages before generating commands. Do not translate by renaming one menu. |
| Wi-Fi / CAPsMAN | The available `wireless`, `wifiwave2` or `wifi` menu depends on release, hardware and packages. v7 can still use legacy `wireless`/CAPsMAN. Detect, do not infer from major version alone. |
| IPv6 | Addressing, routes, ND/RA and firewall have separate menus in both versions. IPv4 rules do not protect IPv6 traffic. |
| Exports | v6 supports `hide-sensitive`; v7 normally hides secrets and uses `show-sensitive` to reveal them. Verify exact options before saving. |
| API login | Modern API uses `/login` with separate `=name=` and `=password=` words. A broken legacy MD5 client does not prove bad credentials or API incompatibility with v7. |

## Pick probes from the symptom

- Routing/failover: relevant route details/active flags, interface state, reachability to gateway and destination, return route, selected routing table. Inspect recursive scopes, routing rules and connection marking where relevant.
- Firewall/NAT: rule order, counters before/after a bounded test, interface lists, connection tracking and FastTrack interactions. Do not flush connection tracking as a default test; existing connections can retain their NAT mapping.
- VLAN: bridge ports, PVID, ingress filtering, VLAN membership (including bridge/CPU), hardware-offload flags and the management path. Stage management access before enabling filtering.
- DNS/DHCP: service configuration, leases/networks and an actual client-side resolution/renewal test when available. Router DNS resolution alone does not establish client DNS success.
- Performance: multiple samples, interface traffic/errors, CPU/profile and hardware limits under comparable load. SSH handshake can distort a single immediate CPU sample. Bound monitoring and avoid streaming commands without an exit.
- Logs: `/log print where topics~"error|warning"`; log classification uses `topics`. Limit output further to relevant terms/time using parameters supported by the actual release.

Use `count=N` for ping and `once` where supported. `monitor-traffic INTERFACE once` places the interface before `once`. Bounded loops should collect only enough samples to answer the question. Do not enable packet capture or persistent debug logging without a task-specific reason and scope.

## API helper

```powershell
node "<skill_dir>/scripts/ros-api.js" --host=ROUTER_IP --user=USER --tls --json '/system resource print'
node "<skill_dir>/scripts/ros-api.js" --host=ROUTER_IP --user=USER --dry-run '@C:/path/to/work/commands.json'
```

Set `MIKROTIK_PASS` securely in the invoking process; the helper assumes no host/user/password defaults. TLS uses normal certificate verification; private CA: `--ca=PATH`, optional expected DNS name: `--servername=NAME`. Plaintext API needs `--allow-insecure` and task authorization for that transport. A dry run validates/translates without connecting.

For exact protocol control, the JSON command file is an array of API sentences:

```json
[["/system/resource/print","=.proplist=version,board-name,cpu-load"],["/interface/print","?disabled=false"]]
```

Simple CLI paths are converted (`/system resource print` becomes `/system/resource/print`); attributes become separate API words. Use JSON for quoted values and filters. CLI scripting, `[find ...]`, compound statements and file upload are deliberately unsupported: use SSH/SFTP. Modern login requires RouterOS 6.43+; use SSH on older releases. `!trap` and `!fatal` stop execution before the next command; connection/request timeouts fail visibly. After an uncertain write, inspect state before retrying.

Official [RouterOS API protocol](https://help.mikrotik.com/docs/spaces/ROS/pages/47579160/API) documents API sentence paths, attribute words and replies.
