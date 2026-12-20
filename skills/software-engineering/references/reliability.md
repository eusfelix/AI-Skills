# Runtime behavior and recovery

## Find the commit point

Draw the sequence from accepted input to durable effect to acknowledgement. For each interruption ask what the caller knows, what the system actually committed and how a retry discovers that state. Include timeouts, cancellation, process death and partial batch success.

| Failure window | Required distinction |
| --- | --- |
| Before the state change | A clean failure can be retried if the operation permits it. Confirm no earlier side effects occurred. |
| After a local write, before event publication | Consider a durable event record in the same transaction. Account for retried publishing and consumer deduplication. |
| After external acceptance, before local confirmation | Reconcile by a stable operation ID. Blind retry can repeat an irreversible effect. |
| After success, before response | Return the original result for the same valid request. A changed payload under the same key needs an explicit conflict policy. |
| During a batch | Track item-level success, failure and unknown outcomes. Resume only eligible work. |

Scope idempotency keys to the real owner and operation. Compare normalized business inputs including units and currency. Store enough information to replay the outcome, define the retention window and handle in-progress requests. Keep multiple clients, background workers and external providers in the model. A local transaction cannot make an unrelated remote call atomic.

## Races and lifetime

- Identify each shared invariant and its authoritative enforcement point. A read followed by a write can race even when each call is atomic. Consider a conditional update, uniqueness constraint, version comparison or bounded critical section. Check affected row count and conflict behavior. A process-local lock does not coordinate machines.
- Interleave workers A and B explicitly. Try the same key with the same payload, the same key with different payloads and different keys competing for one remaining unit. Test cancellation while waiting and rollback after partial work. Verify the total, identities and outcomes.
- Establish lock order and bounded waits. Keep expensive computation and remote calls outside critical sections where semantics permit. Propagate deadlines and cancellation through queues. Cap retry amplification across layers and retry only eligible transient failures within the budget.
- Map each acquisition to an owner and release on normal return, early return, exception and cancellation. Check listeners after repeated mounts, timer cancellation, connection returns, file closure and worker shutdown. Compare outstanding handles and retained objects after equivalent work and idle periods. A growing cache alone does not establish a leak.
- For asynchronous UI, match the result to the current request or generation. Test slow A then fast B with A finishing last. Prevent stale A from overwriting B. A cancelled client request may still commit on the server.

## Migrate without losing writes

1. Inventory readers, writers, jobs, reports and older binaries. Establish forward and backward compatibility and a recovery point.
2. Introduce structures old versions tolerate. Plan the source of truth while versions coexist. If two representations are written, define consistency and repair on partial failure.
3. Backfill in bounded, restartable batches with stable keys. Preserve newer concurrent writes. Test interruption and resumption. Compare missing IDs, duplicate IDs and representative values, not just totals.
4. Verify new reads with historical data and current writes. Track errors and mismatch rates. Define when to pause or revert traffic. A binary rollback must still read records created by the newer version.
5. Retire old structures only when compatibility requirements and the recovery window allow. Destructive cleanup is a separate consequential action.

## Cost and production signals

Estimate time and space growth. Count network round trips, serialization, queries per item, unbounded collections and repeated full scans. A list endpoint fetching one owner per row issues N+1 queries. For a batched alternative check stable ordering, missing owners, duplicate keys, tenant boundaries and payload size. Compare both correctness and query counts at small and realistic cardinality.

For a proposed optimization use equivalent load, cache state and input distributions. Include failures, successful throughput and tail latency. Set a rollback signal before rollout. Prefer bounded metrics and redacted correlation IDs over raw payload logs. Pair with `performance-engineering` for measurement or `log-analysis` for cross-service evidence when available.
