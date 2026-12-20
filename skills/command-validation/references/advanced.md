# Detect target drift after a successful preview

A plan lists two test resources. The command still reads “apply current plan”, but the active profile has changed. Compare the effective inputs inside the execution environment.

| Bind at preview | Compare just before execution |
| --- | --- |
| Program and interpreter | Resolved executable, working directory, shell and argument boundaries |
| Target | Account, project, region, endpoint and immutable resource IDs |
| Payload | Revision, plan digest, input files and effective selectors |
| Effect | Created, changed and removed IDs, including implicit dependencies |

A preview can still evaluate substitutions, contact a service or run hooks. Inspect these before running it. For generated names, inspect how the actual shell passes a synthetic path containing spaces, brackets and a leading dash to an inert argument printer. Avoid real credentials.

An unchanged count can conceal replacement of both IDs. Compare sets and effects. If scope drifted, reconstruct the approved target and revalidate. Prefer conditional application tied to the reviewed version. Report any remaining race window.
