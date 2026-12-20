# Recalculate the critical path with one shared specialist

A migration needs schema preparation (2 h), an export (3 h) and validation setup (2 h) both after preparation, then a rehearsal (1 h) after both. With independent staff the earliest finish is 2 + max(3, 2) + 1 = 6 h. If export and setup require the same person throughout, the earliest finish becomes 8 h.

- Split attended work from unattended runtime. If the export needs only 15 minutes of setup, confirm the specialist can leave it running and complete validation setup within the remaining time.
- Include access windows, evidence collection, handoff delays and rollback time. A hard deadline applies to a safe restored state when rollback must fit inside the window.
- Compute the latest safe start by working backward. A 6-hour plan with 2 hours reserved for rollback and a 20:00 deadline must start by 12:00.

Name the decision owner, the evidence needed to proceed and the first checkpoint at which delay requires rescheduling. Update remaining dependencies after each observed duration.
