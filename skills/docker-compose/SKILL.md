---
name: docker-compose
description: "Diagnose Compose stacks, container restarts, service discovery, volumes, health checks and controlled image upgrades. For disposable local execution use openterminal."
---

# Docker Compose operations

Check the current Docker context and `docker compose version` on Windows, Linux or macOS. Distinguish the CLI host from the daemon. Check engine OS, architecture, mount sharing, filename case and bind path translation before changing a project.

Identify the Docker context and engine, Compose version, project name, file order, profiles, working directory and environment source. Operate on the selected project. Verify which resources are shared. Avoid printing interpolated secrets or whole inspect objects.

1. With the verified project options run `docker compose config --quiet`, `docker compose config --services` and `docker compose ps -a`. Compare desired service names with actual containers, images, status, mounts, networks and published ports. Check tool help for supported flags.
2. For a failing service inspect recent bounded, redacted logs and exit state. Compare restart timestamps, memory limits, health output and dependency readiness. Exit 137 indicates a kill signal in common environments. Corroborate with OOM state and host logs before assigning cause.
3. Trace one connection from the actual caller. On a shared Compose network use the service DNS name and container port. The published host port belongs to the host path. Verify listener bind address, DNS, network membership, authentication and service readiness in order.
4. Before replacement, record image digest, effective configuration and persistent storage identity. Inspect bind sources and access rights. Verify backup and cross-version data compatibility. Preview affected dependencies and recreate only the approved scope. Preserve named volumes and external networks.
5. Validate from the client after startup, check restarts over time and confirm persistent records survived. Revert to the known image/config only when the data format permits it. Preserve failure evidence if startup migrated data.

Example. The host can reach the database at port 15432 while the app calls localhost:15432 in its own container. With a shared network and database service db listening on 5432, test db:5432 from the app. A successful connection followed by an authentication error moves the investigation to credentials and grants.

For dependency ordering, use a meaningful health probe and the supported service_healthy condition where appropriate. Clients also need bounded retry after later dependency restarts. [Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/)

[Compose service names and network boundaries](https://docs.docker.com/compose/how-tos/networking/)

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a container engineer and an independent persistence and isolation reviewer.
