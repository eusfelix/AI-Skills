# Find the failed phase

Collect the exact phase, sanitized numeric response, direction, time and last confirmed byte count. Preserve the first meaningful failure. Check one variable at a time with a harmless authorized operation.

| Signal | Evidence and next decision |
| --- | --- |
| TLS fails before login | Verify explicit versus implicit mode, hostname, clock, chain, client trust store and endpoint. Stop on certificate mismatch |
| 530 on login | Check account scope, required encryption, identity provider and lockout status with the owner. Stop retrying rejected credentials |
| Login succeeds but listing hangs or 425 | Login used the control channel. Listing opens a data connection. Compare EPSV/PASV behavior, advertised endpoint, NAT and the provider's configured passive range |
| Data TLS fails | Check private data protection, certificate handling and server TLS session reuse requirements. Match compatible client and provider policies |
| 421 or intermittent disconnects | Compare concurrency, idle deadline and per-account limits. Reduce workers before retrying confirmed non-effects |
| 426 during transfer | Inspect the temporary destination, server completion reply and whether any worker is still writing |
| 450, 550 or 553 | Match the operation, login root, case, pathname encoding, parent permissions, existence, policy and locks. A 550 alone cannot distinguish absent from denied |
| 452 or 552 | Verify quota, disk space, inode availability and server allocation limits before restarting |
| Transfer appears successful, content differs | Check text conversion, source mutations, truncation, filename normalization and whether a different origin serves the public request |

In passive mode the client initiates the data connection. EPSV normally uses the control peer address. Do not follow an unrelated server-advertised address. Active mode requires an inbound connection to the client. Avoid switching modes or widening firewall rules blindly. [RFC 4217](https://www.rfc-editor.org/rfc/rfc4217) describes FTP with TLS. [RFC 3659](https://www.rfc-editor.org/rfc/rfc3659) describes machine listings, file size and restart semantics.

## Lost final reply

A 150 response indicates a preliminary step. If the connection drops after all bytes were sent, inspect the original temporary path before a repeat. Confirm expected length and digest and account for delayed writes. If a rename was attempted, check both old and new names. If neither can be verified, leave the result unknown.

Resume only in binary mode with compatible server and client restart support for that direction. Prove the partial file is the exact prefix of the same stable source. A matching length alone is insufficient. If prefix verification is unavailable use a fresh staged copy when authorized. Never append blindly. For a failed cutover verify which version the consumer sees and preserve both copies until the responsible owner resolves divergence.
