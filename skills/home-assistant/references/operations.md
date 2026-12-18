# Operate and recover Home Assistant

## Identify the installation

Check [installation type](https://www.home-assistant.io/installation/), Core version and architecture. Record the last working revision, storage location, time zone and recent changes. On Home Assistant OS distinguish Core, Supervisor, apps and host issues. On Container trace the image digest, persistent configuration mount, external services, network and radio passthrough. Use `docker-compose` for compose-managed dependencies. Do not assume Supervisor tools exist in Container. For older installations verify the actual service manager and migration requirements.

1. Determine whether the item is owned by a UI config entry, YAML, package, blueprint or custom integration. Avoid hand-editing internal `.storage` files. Preserve includes, filenames and secrets references. Check for duplicate top-level keys, incorrect list shape and case-sensitive paths on the target.
2. Capture the earliest relevant startup error and dependency chain. If only one integration fails, check upstream availability, credentials, rate limits, DNS, time and version changes before touching the instance. Limit debug logging to the affected integration and restore previous verbosity.
3. Validate a minimal diff with the native configuration check available for this installation. A YAML parser alone misses integration schemas, rendered values and entity availability. Reload the narrowest supported component only after checking in-flight automations. For restart plan local access, affected devices, a maintenance window and rollback.
4. Verify startup logs, expected entities, helper restoration, one representative trace and continuity of telemetry. For custom components and HACS updates, isolate one change at a time. Review upstream release notes and compatibility first.

See [configuration](https://www.home-assistant.io/docs/configuration/), [includes](https://www.home-assistant.io/docs/configuration/splitting_configuration/), [troubleshooting](https://www.home-assistant.io/docs/configuration/troubleshooting/) and [common tasks](https://www.home-assistant.io/common-tasks/general/).

## Recovery before updates

- Define maximum acceptable data loss and downtime. Inventory configuration, secrets, applications, media, recorder database, MQTT broker, coordinator state, ESPHome projects, Matter/Thread credentials and external volumes. Check exactly what a [backup](https://www.home-assistant.io/integrations/backup/) covers. Arrange consistent separate copies for dependencies outside it.
- Store a verified copy off-host. Keep the decryption key or emergency kit separately and privately accessible during an outage. Record the compatible image or version and the matching database point. A downgrade alone may be unsafe after schema migrations.
- Rehearse restore on an isolated network with radios detached and no production broker, cloud callbacks, notifications or device access. Restored automations can run immediately. Check configuration, authentication, representative history and entity identities. Measure recovery time and record gaps.
- At cutover fence the old controller before enabling the replacement. Reattach one dependency at a time. Verify expected offline defaults, manual override and feedback before restoring automation. If identities mismatch or outputs change unexpectedly, isolate the replacement and recover the last consistent set.

## Remote access and privacy

Separate local access, DNS, certificate chain, reverse proxy, WebSocket upgrade and authentication. For proxy issues compare the same session path locally and externally using existing sanitized evidence. Trust forwarded headers only from the actual proxy chain. Avoid wide trusted networks, public unauthenticated endpoints or direct exposure as troubleshooting shortcuts. Preserve a local admin recovery path, separate user accounts and MFA. Treat webhooks, backup files, traces, camera URLs and tokens as sensitive. Rotate exposed credentials through an approved process.

Consult [securing Home Assistant](https://www.home-assistant.io/docs/configuration/securing/), [remote access](https://www.home-assistant.io/docs/configuration/remote/) and [HTTP proxy configuration](https://www.home-assistant.io/integrations/http/).
