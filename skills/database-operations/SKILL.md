---
name: database-operations
description: "Diagnose slow SQL queries, lock contention, replication lag, capacity or failed schema changes on PostgreSQL, MySQL and MariaDB. Plan live migrations and backfills. „Baza de date are interogări lente și blocaje.” For application logic and API bugs use software-engineering."
---

# Database operations

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Use the installed database client or an approved remote session on any OS. Keep SQL in a reviewed UTF-8 file for complex queries. Resolve client paths locally and database server paths on the server.

For a matching case, see [Trace stale reads without repeating a write](references/advanced.md).

**A migration waits behind a quiet connection.** Identify engine, database, blocked operation and lock owner in a time-bounded read-only snapshot. For PostgreSQL distinguish waiting sessions from blockers using activity and blocking PID information. For MySQL inspect transaction and metadata lock evidence supported by that version. A session can hold a transaction while idle. Confirm owner, rollback cost and application impact before any cancellation. Recheck queue and application latency together.

Identify engine and version, database, environment, primary or replica, tenant scope and connection path. Ask for the smallest redacted sample including parameter types and timing. Check clock, deployment window, transaction semantics and actual privileges. Use read-only metadata first.

## Diagnose by symptom

- **Slow query** — Compare latency distribution, frequency and rows returned with a healthy interval. Inspect a plan without execution first. Check estimates, filter selectivity, join order, casts, sort spills and existing index prefixes. Execution-based plan tools can run the statement. Use an isolated representative copy for expensive or mutating tests.
- **Blocked writes** — Map waiter → blocker → transaction start → owning request. Separate lock waits from long execution and pool starvation. Resolve the cause with the application owner. Terminating a session can initiate expensive rollback.
- **Stale reads** — Compare committed state at the writer and the actual reader, replica replay position, transaction snapshot and application cache. Establish lag units and observation time. For read-after-write requirements consider scoped writer reads before topology changes.
- **Connection exhaustion** — Compare pool sizes times process replicas to the usable database budget. Include migrations, workers and management reserve. Inspect checkout time and idle transactions before increasing limits.

## Change data or schema

1. Review compatibility, lock behavior and implicit commits for the exact engine. Estimate affected rows, temporary space, replication impact and recovery. Preview the same predicate and tenant scope. Recheck counts in the write context to detect races.
2. Prefer additive changes, compatible readers and writers, then bounded backfill by stable unique key with a saved cursor. Make retries idempotent and avoid overwriting newer writes. Pause on excess lag, blocking, errors or unexpected affected counts.
3. Verify totals by partition, nulls, duplicates, constraints and application success under both old and new clients. Retire old structures only after rollback dependencies expire and removal is authorized.

Example. A list endpoint slows after deep pagination. Compare first and late pages. For cursor pagination, use a stable tie breaker such as creation time plus ID, matching the sort direction and index. Test equal timestamps and concurrent inserts for skipped or repeated rows. Return the plan evidence, residual risk and a reproducible check.

[PostgreSQL EXPLAIN and the execution effects of ANALYZE](https://www.postgresql.org/docs/current/sql-explain.html)

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a database engineer and an independent migration and integrity reviewer.
