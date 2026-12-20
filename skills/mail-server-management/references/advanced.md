# Isolate intermittent rejection by outbound path

Start with a redacted recipient timeline. Match the submission, local queue ID, actual outbound relay, source IP family, destination MX, SMTP stage, enhanced code and final disposition. Queue IDs can change across relays.

Compare one accepted and one rejected message with similar sender, destination and time. Separate these branches.

- Rejection before message content points first to connection identity, reverse DNS, greeting, sender or recipient policy at that stage. Inspect the exact response.
- Failures only from one egress address warrant comparing its PTR and forward mapping, envelope sender authorization, actual signing path and provider response. Check IPv4 and IPv6 independently.
- For failures after content transfer compare the receiving system's trusted authentication results, aligned domains and modifications after signing. Distinguish acceptance by a relay from inbox delivery.

Use an authorized test mailbox and unique message IDs. Reconcile existing deferrals before resending. Verify the corrected path itself carried the test. A successful message over another route cannot clear the failing route.
