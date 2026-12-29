---
name: network-diagnostics
description: "Trace a failing connection from a Windows, Linux or macOS client. Isolate packet loss, timeouts, DNS, TCP, TLS, HTTP, VPN, IPv4/IPv6, MTU and VLAN faults. „Se pierd pachete” or „site-ul merge doar pe altă rețea”. For a new addressing or routing plan use network-engineering."
---

# Network diagnostics

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

For a matching case, see [Trace a site that works in only one client](references/advanced.md).

**Small requests work but larger transfers stall.** Hold route, protocol, destination and client constant. Compare a bounded small and large payload on the same permitted path with a known working path. Separate a repeatable size threshold from a fixed elapsed timeout. Correlate any retransmissions and packet-too-big evidence with tunnel overhead. Missing ICMP alone is inconclusive. Validate the original transfer before changing unrelated network settings.

## Compare the smallest useful pair

| Observed pair | Leading boundary | Next discriminating observation |
| --- | --- | --- |
| Name fails, pinned IP with original hostname succeeds | Resolver or address selection | Compare A/AAAA answers and resolver view from affected client |
| TCP connects, TLS fails | TLS termination | Check SNI, certificate name, chain and client clock |
| Small requests work, large transfers stall on VPN | Path MTU, loss or intermediary | Compare sizes, retransmits and tunnel MTU before tuning |
| One client fails, another works | Client route, proxy, policy or identity | Match DNS answer, family, source address and chosen interface |

Example. IPv4 succeeds, IPv6 times out. Test both against the same hostname and port, recording resolved addresses and proxy use. Compare the IPv6 route and return path. Preserve the working control while narrowing the fault.

## Safe mode for sensitive decisions

Use `safe-mode` alongside this skill to respect the user's selected Safe Mode or Automatic Mode for the session. Follow applicable runtime permissions and verify technical outcomes.

Locate the failing boundary and verify the user's actual service from the affected endpoint. Do not substitute a successful ping or an unverified configuration theory for an answer.

## Expert team on every invocation

Read [references/expert-team.md](references/expert-team.md). For every top-level objective, the parent manages the investigation with a network/domain expert and an independent verification/safety reviewer. Reuse and rebrief the existing task team across related skills and follow-ups. Both must contribute, even for a small objective; scale their work to the task. If already acting as an assigned child reviewer, perform that role directly without creating another team. Only the parent executes mutations. When delegation is unavailable, disclose it and use explicitly labeled sequential reviews; never invent agents or claim independent review.

## Establish one reproducible flow

Reuse the supplied context. Record source host/interface or namespace, destination name/IP, address family, protocol/port, observed error, expected behavior, timestamp/timezone and last relevant change. Ask only for a missing target, access method or other fact that blocks a useful next test. A URL's path/query can contain secrets: retain only what the test needs.

Discover OS/tool versions and whether execution is on the affected endpoint, a jump host, a guest/container or its hypervisor. Make that vantage point explicit. Define a small comparison: failing versus working client, IPv4 versus IPv6, LAN versus VPN, or hostname versus pinned address. Keep other variables constant.

## Investigate in discriminating steps

1. Establish link/address and selected route/source, then test the intended service. Choose the branch that separates the leading hypotheses; do not run a universal full-system dump.
2. Record each command's relevant output, error and elapsed window. Distinguish unavailable tools, permission denial, timeouts, absent entries and negative results. Use a process deadline where a tool has no usable timeout. Bound traffic and output; stop a test after it answers the question.
3. Update a short evidence ledger: observation, what it supports, what remains unproved, next discriminating test. Correlate logs/counters over the same interval. One endpoint's outbound packet proves neither delivery nor the return path.
4. Choose remediation only after locating the boundary. Reuse existing authorization; diagnostic access is not blanket authority to reset adapters, disable protection, restart networking, flush routes/DNS or modify routers. Coordinate changes through the owning skill with a saved baseline, concrete undo and protected management path.
5. Repeat the original application-level test from the original source after any fix, plus the relevant working comparison. If access or evidence is missing, state the most specific supported conclusion and the exact next test.

Load only the relevant reference:

| Symptom or branch | Reference |
|---|---|
| Initial Windows/Linux/macOS endpoint checks | [references/endpoints.md](references/endpoints.md) |
| Names resolve incorrectly; connection succeeds but HTTPS/application fails | [references/dns-tls-http.md](references/dns-tls-http.md) |
| Wrong source/path, VPN-only failure, asymmetry, IPv6 or large transfers stall | [references/routing-vpn-mtu.md](references/routing-vpn-mtu.md) |
| Guest-only fault, VLAN/bridge/bond issues | [references/layer2.md](references/layer2.md) |
| Need packet evidence beyond counters/logs | [references/capture.md](references/capture.md) |

## Completion

Respond in the user's language: impact and confirmed finding first, then decisive evidence, changes and verification. Separate confirmed cause, plausible hypotheses and unavailable evidence. Name expert contributions and unresolved disagreement without presenting consensus as proof. Never report a fix from configuration acceptance alone, or an independent pass from structural validation. Preserve useful diagnostic artifacts locally; redact secrets before sharing.
