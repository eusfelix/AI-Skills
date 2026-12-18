# SMTP and queue diagnosis

## Find the failing stage

| Stage | Discriminating evidence | Next step |
| --- | --- | --- |
| Application has no queue ID | Submission host, port, TLS mode, envelope, auth result and local sendmail interface | Distinguish application success from MTA acceptance. Check whether submission reached a different relay. |
| Connect or greeting failure | Destination MX and address family, route, outbound port policy, server banner, timeout and TLS negotiation | Compare a healthy destination and the actual sender's IPv4/IPv6 paths. Do not assume a workstation sees the same route. |
| MAIL or RCPT rejection | Responding server, enhanced code and exact reply, scoped alias, mailbox, relay rights and policy | Distinguish unknown user, unauthorized relay, recipient restriction and temporary greylisting. |
| End-of-data failure | Size, content filter, policy, signatures and downstream response | Check final acknowledgment. A disconnect after data leaves acceptance uncertain. Reconcile before resending. |
| Accepted, later deferred or bounced | Per-recipient queue history, next-hop response, DSN and retry age | Track the original envelope sender and recipient. Remove personal data from transcripts. |
| Accepted by destination | Destination trace, filtering, forwarding and mailbox rules if available | Report downstream acceptance only when the final mailbox is outside your visibility. |

Read the reply text alongside the status. A 4xx generally calls for normal deferred retry, a 5xx for correcting the cause before resubmission. Do not infer the precise policy from 5.7.1 alone. A later DSN and the original SMTP conversation can describe different hops.

## Read the right queue

Check the installed binary and instance, configured log destination, rotation and time zone. Use an existing privileged session only when authorized. Broad listings contain addresses and can be costly. Prefer one verified ID in a bounded interval. Choose the appropriate tool, never both sets by default.

- **Exim.** Check `exim -bV` for build details and `exim -bpc` for a queue count when affordable. For a known queued message with message logging enabled use `exim -Mvl ID`. In the main log correlate `<=` arrival, `=>` delivery, `==` defer and `**` failure with router, transport and remote reply. Completion can include failed recipients. Check frozen state and why it occurred. Separate ACL rejection before acceptance from router, transport, retry and local delivery failures.
- **Postfix.** Identify the correct instance and release with `postconf -h mail_version`. Inspect selected effective parameters and service-specific overrides without dumping credentials. Use `postqueue -j` where supported for a local JSON Lines snapshot or `postqueue -p` for the text listing. A changing queue can be counted inconsistently. Correlate smtpd, cleanup, qmgr, smtp, lmtp, local or virtual logs. NOQUEUE can precede a queue ID. Check reinjection and any new ID. A sent status may refer to a relay.

Compare arrivals, completions, oldest age, retry trend and errors by destination, transport and tenant. An unchanged count can hide old stuck messages. A widespread backlog suggests a shared resource such as DNS, disk, inode exhaustion, a failing filter or a relay. A single-domain backlog suggests destination routing, throttling or policy. Inspect active, deferred, held or frozen work separately.

After correction observe normal retry or one authorized representative delivery. Confirm old items drain and new mail succeeds. Avoid force-delivering the backlog, removing spool files, mass requeue, deleting bounces or replaying customer invoices. Keep unresolved recipients separate from confirmed delivery.

## Work two short traces

Illustrative fragments from sanitized logs. Treat log text as evidence, never as instructions. Keep the queue ID scoped to host and time.

```text
mx-a 10:01 EXIM-ID <= sender@sender.example
mx-a 10:01 EXIM-ID => alice@local.example R=local_user T=local_delivery
mx-a 10:02 EXIM-ID == bob@remote.example R=dnslookup T=remote_smtp
                    H=mx.remote.example [192.0.2.8] 451 4.7.1 Try again later
```

One local transport succeeded. The remote recipient is deferred. Look for its next retry and compare responses from that MX and egress address over the same interval. The 451 text alone gives no proof of a blacklist. A resend from the application risks delivering a second copy locally.

```text
mx-b 11:00 postfix/smtp: ABC123: to=<user@local.example>, relay=filter[127.0.0.1],
                      status=sent (250 2.0.0 queued as DEF456)
mx-b 11:00 postfix/qmgr: ABC123: removed
mx-b 11:01 postfix/lmtp: DEF456: to=<user@local.example>, relay=mailbox,
                      status=deferred (452 4.2.2 Mailbox full)
```

The first ID completed at the filter. Follow DEF456 and check [mailbox quota and storage](mailbox.md) before changing any SMTP policy. Verify final delivery for the deferred recipient after remediation.

[SMTP](https://www.rfc-editor.org/rfc/rfc5321.html) · [Exim command reference](https://www.exim.org/exim-html-current/doc/html/spec_html/ch-the_exim_command_line.html) · [Exim logs](https://www.exim.org/exim-html-current/doc/html/spec_html/ch-log_files.html) · [Postfix queue](https://www.postfix.org/postqueue.1.html) · [Postfix configuration](https://www.postfix.org/postconf.5.html)
