# Routing, VPN, IPv6 and MTU

## Route and return path

On Linux inspect `ip rule show` and only relevant tables from `ip route show table all`; distinguish locally generated from forwarded traffic. Test the actual source/destination, and a mark/VRF only when the flow uses it:

```sh
ip route get 192.0.2.10 from 192.0.2.20
ip -6 route get 2001:db8::10 from 2001:db8::20
```

An `ip route get` lookup models routing selection; it is not packet delivery. Include namespace, ingress and policy context when relevant. Do not infer the reverse path from the forward route. [iproute2 route manual](https://man7.org/linux/man-pages/man8/ip-route.8.html)

Correlate source route, destination listener, reply route and stateful firewall/NAT observations. For multihomed IPv4 Linux, inspect existing `net.ipv4.conf.all.rp_filter` and the ingress interface's value when asymmetric-path evidence warrants it; effective validation uses the maximum of these values. Strict validation can reject legitimate asymmetry. Do not disable it globally merely to test a theory. Marks, VRFs and policy rules need their real context. [Kernel IP sysctl documentation](https://www.kernel.org/doc/html/latest/networking/ip-sysctl.html)

Traceroute gaps are not proof of packet loss at that hop; routers can suppress/rate-limit replies. Compare endpoint service behavior and a bounded trace using the relevant protocol if supported. Avoid repeated broad sweeps.

## VPN

Separate outer peer reachability, tunnel establishment/rekey, inner source/route, allowed subnets, DNS and return routing. A connected icon or recent handshake does not prove the inner application path. Use the installed VPN's own version-appropriate status tools; never print private keys, full credentials or token-bearing profiles. Check overlapping client LAN/remote subnets and whether the tested traffic actually enters the tunnel. Compare the same destination/port on and off VPN only when doing so preserves management access and user authorization.

## IPv6

Test A and AAAA paths individually. Inspect address scope/lifetime, IPv6 default route and neighbor discovery. A link-local next hop needs its interface context. IPv4 success with IPv6 timeout suggests a family-specific path problem; it does not justify globally disabling IPv6. Distinguish DNS ordering/application fallback from connectivity. Do not transfer IPv4 NAT/ARP assumptions to IPv6.

## MTU and performance

Small responses succeeding while large ones stall suggests, but does not prove, PMTU trouble. Record interface/tunnel MTUs, encapsulation, retransmissions and relevant ICMP errors. Use small-count size probes only to a known peer, checking local `ping` help because Windows, Linux and macOS flags differ. ICMP blocking can make size probes inconclusive; do not apply IPv4 DF arithmetic to IPv6 or to tunnels blindly. Correlate application transfer behavior with packet evidence before changing MTU or MSS.

Measure latency/loss at the endpoints with a bounded interval. Check CPU, retransmissions and interface drops before blaming bandwidth. Preserve family, path, payload, direction and timestamps for comparison. Do not tune congestion control, offloads or socket buffers from a single speed-test result.
