# API automation and supported upgrades

## API contract

Use the installed API schema or API viewer for methods, options, permissions and return shape. PVE `pvesh get` can observe the local API through the authenticated host; remote API access must validate TLS with the deployment CA or other supported independently verified trust mechanism. Do not make `--insecure` the default or silently accept a changed certificate.

For PVE tokens, the header format is `Authorization: PVEAPIToken=USER@REALM!TOKENID=SECRET`. Store/read secrets through the available secret mechanism, never literal command arguments, shell history or output. Separated tokens require both user and token ACLs; effective access is their intersection. Keep scope and expiry appropriate. Do not disable privilege separation or escalate to root to fix an unexplained 403. PBS uses its own authentication/schema; never reuse a PVE header blindly.

Capture each asynchronous operation's UPID and node. Poll the installed status route, typically PVE `GET /nodes/{node}/tasks/{upid}/status`, and retrieve its log. URL-encode path segments using a URL library. `running` means incomplete; `stopped` requires inspecting `exitstatus` and logs. `OK` plus the resource/application postcondition establishes success. Use bounded requests and polling with a deadline and backoff. Deadline expiry leaves outcome unknown; it does not cancel the task. Reconnect and reconcile actual task/resource state before repeating a write, especially create/clone/restore. An HTTP 200 or returned UPID is not completed work.

Keep API method/endpoint, resource ID, intended diff, task ID and verification result in a redacted operation record. Re-read configuration before writing and use digest/concurrency protection where that endpoint supports it. A retry library must not automatically repeat non-idempotent writes.

## Patches and major upgrades

First detect exact PVE/PBS packages, Debian release, running kernel, configured repositories/subscription, boot method, passthrough and Ceph versions. Separate an ordinary package update from a product-major upgrade. Inspect candidate package changes; never blindly replace all repository codenames or run a generic remote upgrade script.

Read the official upgrade guide for the observed source and intended target, its release notes and compatibility requirements at execution time. Follow supported intermediate releases and Ceph/PBS compatibility order. If that exact guide cannot be obtained, prepare an inventory and plan without inventing an upgrade path. A link below is a lookup starting point, not a pinned recipe for every installation.

For a cluster, plan one failure domain at a time, verify supported mixed-version/migration direction, evacuate workloads, retain quorum and Ceph capacity, and wait for health before proceeding. Run the release-specific pre-upgrade checker if available; resolve blocking findings. Protect independent console access, tested guest restores, host configuration and boot recovery. Major upgrades do not have a universal package-downgrade rollback.

After the authorized update/reboot, verify expected running kernel/packages, services, cluster and storage health, scheduled backups, guest starts and application paths. Report any reboot pending, degraded state or unresolved precheck issue.

Sources: [PVE token access model](https://github.com/proxmox/pve-docs/blob/master/pveum.adoc), [Task status implementation](https://github.com/proxmox/pve-manager/blob/master/PVE/API2/Tasks.pm), [official PVE upgrade guide lookup](https://pve.proxmox.com/wiki/Upgrade_from_8_to_9), [PBS documentation](https://pbs.proxmox.com/docs/). Reviewed 2026-10-15. The wiki upgrade page was inaccessible during authoring; no upgrade commands were copied or verified from it. Match source tags/docs to installed packages before relying on master.
