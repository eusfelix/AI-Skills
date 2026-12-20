# Recover apparently missing data after a project rename

A database starts empty after the checkout directory changes. Avoid initializing, importing, pruning or removing volumes while ownership is uncertain.

- Identify the actual engine, Compose project name, file stack, profiles and working directory used on each launch. Inspect only relevant resolved fields, keeping environment values private.
- Compare container project and service labels, actual mount source, destination and database data directory. A new project can create a new named volume. A relative bind source can resolve to a different directory.
- Find the prior workload by verified labels and storage identity. Check for active writers and for new writes to the replacement. Two diverging histories require reconciliation before cutover.
- For authorized recovery validate a consistent copy in isolation with a compatible engine version. Check expected schema, a known record and a recent transaction. Never attach a second database writer to the original files.

Pin the intended storage identity explicitly under the right lifecycle owner. Verify persistence across a controlled recreation and keep both histories until recovery is accepted.
