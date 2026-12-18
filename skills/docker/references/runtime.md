# Runtime, resources and network paths

Replace CT with one verified container ID. Commands use ordinary PowerShell, Bash or zsh quoting. Preserve the confirmed context on every invocation. Limit logs and events to the incident window and keep potentially sensitive output private.

```text
docker container inspect --format '{{.Id}} {{.Image}} {{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}} {{.RestartCount}} {{.State.StartedAt}} {{.State.FinishedAt}}' CT
docker container inspect --format '{{.HostConfig.Memory}} {{.HostConfig.NanoCpus}} {{.HostConfig.PidsLimit}} {{.HostConfig.RestartPolicy.Name}}' CT
docker logs --since 10m --tail 80 --timestamps CT
docker stats --no-stream CT
docker port CT
```

A sample after restart can miss the spike. Inspect a bounded window of daemon events with explicit start, end and container filter. Correlate with the service manager and the actual Linux host's kernel and cgroup evidence when available. Log output depends on the configured driver.

## Choose a branch

- **No server response.** Check endpoint identity, local engine or VM status, permissions, service logs and TLS trust. Separate rootless and system daemons. A different socket can display a different set of containers. Do not replace socket permissions or start a second daemon against the same storage.
- **Immediate exit.** Compare entrypoint and command, working directory, runtime user, mounts and required files with the previous release. Distinguish a successful one-shot task from a failed long-running process. For exit 137 check OOM records, operator stops and whether termination exceeded the grace period. A false current OOM flag does not exclude an earlier event.
- **Slow under load.** Compare request latency with CPU throttling, memory pressure, swap, PID exhaustion, file descriptors, storage wait and upstream latency over the same period. Distinguish an engine VM limit from a container limit. Change one constraint at a time and check other tenants.
- **Healthy process, failing client.** Test the smallest read from the intended client. Trace DNS, address family, routing, shared network, listener interface and port, then TLS hostname, authentication and application response. For container peers on a user-defined network use a stable DNS name and container port. For external clients inspect the published host address, firewall and reverse proxy. An exposed image port alone is not a host mapping.
- **Container needs a host service.** Confirm which host is meant. Check whether the active runtime supplies a host gateway name. Verify approved network policy and listener reachability before adding mappings. Do not use host networking as a universal repair.
- **Permission denied.** Match numeric UID/GID, rootless mappings, read-only flags, parent directory access, Desktop sharing and applicable security labels. Change only the proven mismatch. Avoid broad recursive ownership changes, world-writable modes and disabled isolation.

Before replacing anything, capture the deployment owner, previous immutable image, mount mapping, network aliases, limits, health checks and shutdown behavior. Use the original deployment tool where possible. After recovery inspect restart count over time, workload output and persistence. Separate a process restart from a healthy service.

[Daemon troubleshooting](https://docs.docker.com/engine/daemon/troubleshoot/) · [Resource limits](https://docs.docker.com/engine/containers/resource_constraints/) · [Engine security](https://docs.docker.com/engine/security/)
