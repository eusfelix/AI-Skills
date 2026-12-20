# Find the right execution boundary

Use only the section for the detected stack. Confirm versions, scripts and configuration in the actual project. The filenames below are discovery hints. Never assume every project has the same commands.

## PHP, Composer and hosting applications

- Match the Composer platform requirements and lockfile to the CLI, web worker and scheduled job environments. Compare extension availability, configuration, working directory, timezone and deployment revision. A CLI-only pass can miss an older web runtime.
- Exercise form data as it arrives over HTTP. Compare a missing field, null, the string "0", the number 0 and an unchecked checkbox. Define normalization before truthiness or equality checks. Validate money as a currency plus an amount with explicit precision and rounding. Preserve leading zeros on identifiers.
- For modules and hooks inspect the caller's expected return type, exception behavior, registration and invocation count. Verify duplicate callbacks, cancelled operations and scheduler retries on synthetic records. Do not edit vendor files where a supported extension point exists.

## JavaScript, TypeScript and browser applications

- Identify package manager, workspace, runtime, bundler and separate client/server entry points. Check the actual package export, type declaration and emitted artifact. Type checking alone cannot validate runtime JSON.
- Exercise an omitted key, explicit null, zero and empty string across serialization. Check large identifiers for precision loss at the API boundary.
- For UI changes test invalid input, error recovery, double activation, browser navigation and a late response. Observe loading and focus transitions, keyboard access and a narrow viewport. Verify that success survives reload. Pair with `web-design` for layout and `in-app-browser` for an explicitly requested visible session when available.
- For async code verify rejected promises reach the caller, listeners detach, timers stop and stale data cannot replace newer state. Test with controlled promises rather than fixed delays.

## Python, scripts and automation

- Check the active interpreter, environment, packaging configuration and import roots. Run a consumer from outside the source tree when packaging matters. Detect tests that pass only because a developer checkout shadows the installed package.
- Exercise paths containing spaces and non-ASCII text, empty input, malformed records and interruption during output. Verify the exit status and exact output artifact. If failure must preserve a prior file, simulate a failed write and compare the old bytes.
- For workers, distinguish CPU work from blocking I/O in async paths. Test shutdown with a pending task and ensure cancellation does not acknowledge incomplete work.

## JVM, .NET and compiled services

- Resolve the repository wrapper, target runtime, build configuration and architecture. Verify public consumers against built artifacts. Include packaging resources, generated code and runtime settings if a clean build differs from the IDE.
- Trace object lifetime across singleton, request and background scopes. Verify cancellation reaches downstream work and resources are released on early exits. Check thread pool starvation before tuning pool sizes.
- For native or compiled modules check ownership transfers, bounds, integer conversions, architecture-specific layout and error returns at language boundaries. Use existing project-supported diagnostics with synthetic inputs. Compare debug and release behavior where optimization matters.

## Database-backed projects

Identify transaction scope, connection lifetime and actual test engine. A mock cannot establish uniqueness under concurrency, isolation, collation, query plans or constraint behavior. Compare stable row identities and totals before and after the operation. Check old and new readers with mixed data versions. For high-volume endpoints measure queries per page, batch limits and order stability under tied sort keys.

## Release evidence

Build from the intended inputs. Identify the tested artifact, revision and target environment separately. Check a representative consumer, the negative path and rollback compatibility. A local build, CI run, published package and live deployment are different claims. Report only those independently established.
