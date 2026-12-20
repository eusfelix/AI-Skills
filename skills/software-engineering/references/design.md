# From requirement to a maintainable change

## Define a thin vertical slice

Use a real caller and a concrete result. For example, “a client can retry a timed-out reservation and receive the existing receipt without consuming stock again”. Capture the input, allowed state transition, response, persistent effect and what must never happen. Separate requested behavior from speculative features.

Map the entry point, adapter, domain rule, state owner, external effects and observer. Locate every relevant caller including workers, scheduled jobs, CLI clients and old readers. Inspect tests and actual dependency versions before inventing a new interface. Check generated clients and source schemas together.

For a new project choose the smallest runnable slice with one end-to-end example and one failure. Follow requested language and platform constraints. Introduce a dependency only when it replaces meaningful complexity and fits the runtime, licensing and maintenance needs. Keep existing lockfile conventions. Avoid changing the entire toolchain for one feature.

## Make architectural decisions explicit

- Identify invariants that must be enforced together. Keep the decision near the state owner. Separate deterministic policy from clocks, network calls, rendering and storage when that makes behavior independently testable.
- For substantial changes compare a local extension to one realistic alternative. Compare caller impact, failure isolation, deployment cost, observability and reversal. State what future requirement would justify the more complex design.
- Keep one authoritative representation for each decision. Extract a module when callers can depend on a smaller stable contract. Avoid adding layers whose only job is forwarding arguments.
- Review dependency direction and lifetime. A reusable library should not silently acquire a global transaction, mutate process configuration or require the application's startup sequence.

Example. Three price paths disagree on rounding. First capture examples at half-unit boundaries, currency precision and refunds. Choose a single owner for rounding policy. Adapt each caller without changing when tax is calculated. Test invoices and exports together. A shared helper doing arithmetic in the wrong order still produces inconsistent totals.

## Preserve contracts

| Boundary | Preserve or explicitly version |
| --- | --- |
| HTTP | Status, error shape, response fields, content type, request defaults, ordering and cursor semantics |
| Library | Public signatures, exception types, return ownership, side effects, documented behavior and supported consumers |
| CLI | Exit code, stdout versus stderr, noninteractive use, quoting, encoding and stable machine-readable output |
| Stored state | Old rows, file formats, precision, nullability, time zones, missing fields and migration path |
| Events | Stable IDs, schema evolution, duplicates, reordering, redelivery and consumer compatibility |

A new enum value or optional response field can still break exhaustive or strict consumers. Exercise at least one affected old reader when compatibility matters. Distinguish an intentional breaking change from an accidental one. Document rollout order and deprecation guidance.

## Refactor without mixing behavior changes

1. Capture current behavior through a stable boundary. Label known bugs so a characterization test does not accidentally become the new requirement.
2. Create a narrow seam around the changing part. Move behavior in small steps and compare representative results before and after. Compare ordered sequences only when order is contractual.
3. Switch callers incrementally. For a pure computation, compare old and new outputs on sanitized fixtures. Never dual-run a side-effecting operation just to compare results.
4. Remove obsolete paths only after checking references including configuration, reflection and generated entry points. Keep functional changes distinct from mechanical movement whenever practical.
5. Review the final dependency graph, docs and examples. Verify a clean build or package import if the public surface changed.
