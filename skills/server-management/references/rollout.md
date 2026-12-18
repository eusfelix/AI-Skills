# Rolling maintenance

1. Establish maintenance scope, allowed disruption, current access, independent recovery console and backup or known-good artifact. Record baseline error rate, latency, throughput, queue depth, replication lag and health from an actual client where available. Set stop thresholds from the service objective.
2. Group by failure domain and role. Check the actual quorum rule and leader ownership. A healthy replica count may hide a shared storage dependency. Exclude failed, draining and warming instances from usable capacity. Identify singleton schedulers and stateful writers.
3. Preview the change. Check package removals, schema compatibility across mixed versions, disk for temporary files, boot prerequisites and restart behavior. Plan rollback of state separately from rollback of binaries.
4. Start with one representative low-impact target. Drain traffic and confirm requests and background work have finished or safely transferred. Apply the approved change, verify active version, process, listener, logs and application transaction. Rejoin gradually.
5. Compare a representative traffic interval against the baseline. Halt on new errors, lost management access, degraded quorum, growing backlog or unknown write state. Reconcile any incomplete step before continuing. A quiet idle instance still needs a representative probe.
6. Advance only after redundancy recovers. At completion reconcile the target list and active versions, clear temporary maintenance settings, verify alerts and document any pending reboot or follow-up.

For an isolated singleton, state the actual outage exposure and obtain the necessary window. Never promise zero downtime from a rolling plan alone.
