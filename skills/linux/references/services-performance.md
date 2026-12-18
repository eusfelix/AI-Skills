# Service and performance decisions

Use installed command help/manuals for syntax and privileges. Run only checks relevant to the symptom; start with existing tools, bounded output and short sampling windows. Installing profilers, tracing production requests or enabling debug logs is a change with load/privacy costs.

## A service does not work

On a systemd host inspect the exact unit and any socket/timer activation: `systemctl status`, `systemctl show`, `systemctl cat`, dependencies and `journalctl --unit=UNIT --boot --since=TIME --no-pager -n 200`. Validate UNIT/TIME as data and supply argument arrays rather than interpolated shell text. Redact secrets in unit/environment output. Record `Result`, exit code/signal, restart rate, effective executable, user, working directory and sandbox/resource settings. A masked/disabled unit, missing executable, unavailable dependency and crash require different actions.

Correlate application logs and a real local or remote application probe with unit state and listeners. In containers or non-systemd init systems inspect the actual supervisor and logging destination. No journal access does not mean no errors. Previous-boot evidence may be absent without persistent logging.

For configuration changes use the daemon's own syntax checker first. Prefer supported drop-ins over editing vendor unit files; inspect overrides and ordering. `daemon-reload` reloads unit definitions, not the application's configuration. Confirm whether the daemon supports reload; avoid restarting dependencies or every service. systemd command lines are not ordinary shell scripts: verify quoting, expansion and executable rules instead of inserting shell operators into `ExecStart`.

## The machine or workload is slow

Establish workload latency/throughput and a comparable baseline before changing kernel parameters. Collect a short time series and distinguish these explanations:

| Evidence | Next discriminator |
|---|---|
| High load | Runnable work versus uninterruptible tasks, CPU count/quota and steal time; load is not CPU utilization |
| CPU saturation | Per-process/thread usage, run queue, throttling, frequency/thermal evidence and guest steal; a profiler only after narrowing scope |
| Memory pressure | Available memory, swap activity, faults, PSI and kernel/service OOM records; cache usage alone is not a leak |
| Cgroup-local slowdown/OOM | Map PID/service to its real cgroup; compare limit, usage, `memory.events`/local events and `cpu.stat` deltas where supported; host free memory cannot disprove a limit |
| I/O latency | Device latency/queue, process I/O, filesystem/mount layer and kernel errors; `%util` alone cannot establish modern-device saturation |
| No local saturation | Application locks, upstream dependency, DNS/network, database or storage backend; coordinate the relevant skill |

Use existing `vmstat`, `pidstat`, `iostat`, `/proc`, `ps` or equivalent; check availability/version first. PSI is conditional on kernel/configuration and scope. A zero/absent metric is not proof of health. Check cgroup v1/v2/hybrid before interpreting files; do not change hierarchy or write controller limits during discovery. Do not clear caches, kill the busiest process, disable swap or raise every limit as a diagnostic shortcut. State overhead and duration before `perf`, eBPF or packet traces, minimize captured data and clean up temporary tracing.

Official sources checked 2026-10-15; match the installed release rather than assuming latest syntax:

- [Debian systemd journalctl manual](https://manpages.debian.org/trixie/systemd/journalctl.1.en.html): boot/unit/time filtering and journal visibility.
- [Debian systemd virtualization detection manual](https://manpages.debian.org/trixie/systemd/systemd-detect-virt.1.en.html): environment identification.
- [Kernel cgroup v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html): hierarchy, process membership and resource interfaces.
- [Kernel PSI documentation](https://cdn.kernel.org/doc/html/latest/accounting/psi.html): system and cgroup pressure measurements.
