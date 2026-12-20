# Separate concurrent changes with a counterfactual

A release and a traffic shift happened within five minutes. Errors rose only in one pool. Match the same operation, region, payload size and time window before choosing a cause.

| Observation | Explanation it tests |
| --- | --- |
| Old and new builds fail on the same dependency | Shared dependency or workload exposure |
| Only the new build fails under identical load | Build-specific path or configuration |
| New build succeeds at low load, fails at high load, old succeeds at both | Interaction between release and load |
| Error counters rise but independent outcomes stay normal | Telemetry or classification change |

Inspect how traffic was assigned. A canary receiving larger tenants is a biased comparison. If a cell is missing, use a sanitized replay in isolation or mark the inference provisional.

Trace the mechanism from trigger through failed safeguard to user impact. Recovery after rollback supports a hypothesis but may coincide with draining queues. Propose a prevention test that reproduces the failure before the fix and passes after it under the same exposure.
