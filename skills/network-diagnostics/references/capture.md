# Bounded packet evidence

Capture only after defining the question, target flow, relevant interface/namespace, observation window and expected discriminating packets. Prefer existing logs/counters when sufficient. Captures can expose DNS names, addresses and plaintext payloads; even truncated packets can contain credentials. Keep files local with restricted access; share a redacted summary by default, not the raw file.

Check the installed tool and version. With an existing Wireshark/dumpcap installation, enumerate interfaces with `dumpcap -D`, then substitute the observed interface, target and local output path:

```sh
dumpcap -i 1 -p -f 'host 192.0.2.10 and tcp port 443' -s 128 -a duration:30 -a filesize:4096 -w '/path/to/work/flow.pcapng'
```

This requests non-promiscuous capture, a narrow capture filter, truncated packets and both duration/file-size stop conditions. `filesize` is in kB. Choose the snap length to answer the question; truncation can remove evidence and is not anonymization. Capture requires suitable privileges/driver support; do not change system permissions or install drivers silently. On Windows use an existing local writable path and shell-appropriate quoting. [Wireshark dumpcap manual](https://www.wireshark.org/docs/man-pages/dumpcap.html)

For PMTU investigations, the sample TCP-only filter excludes IPv4 fragmentation-needed and IPv6 Packet Too Big messages. Include the relevant ICMP/ICMPv6 control traffic during the same bounded attempt: an intermediate router's source address may differ from the target, so a blanket `host TARGET` restriction can hide the decisive error. A filter shaped as `((host TARGET and tcp port PORT) or icmp or icmp6)` can preserve this evidence after replacing TARGET/PORT with observed values; narrow control-message types where supported without assuming fixed IPv6 header offsets. This includes additional control traffic: minimize the capture window and data retained, and associate messages with the intended flow using their quoted original packet. Check that snap length preserves the needed quoted headers.

If using tcpdump instead, inspect local help first and enforce both a process deadline and file bounds: a packet-count limit alone can wait indefinitely on a quiet interface. Avoid `-A`, `-X` and full payload capture unless needed and authorized. Do not capture all interfaces or all hosts for convenience.

Record the capture point and clock offset. A SYN without SYN-ACK observed at the client leaves multiple possible causes; a synchronized server capture can separate non-arrival from missing response/return path. RST origin and retransmission direction matter. Packet checksums affected by offloading and duplicate observations on virtual/aggregate interfaces need interpretation. The reviewer checks that the conclusion follows from the observation point and that payload collection stayed within scope.

Stop and verify capture exit, file size and whether packets were dropped. An empty file can mean a wrong filter/interface, absent traffic or missing privileges. State those limits. Keep only artifacts needed by the task; do not upload, retain indefinitely or delete user-provided originals as a side effect.
