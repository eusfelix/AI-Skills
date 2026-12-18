# Test a replacement without exposing a host port

Use a fresh directory with just [compose.yaml](../examples/compose.yaml) and [override.yaml](../examples/override.yaml). Use a trusted local Linux engine and recent Docker Compose. Check the example and the approved Python image before running. Replace LAB in **every command** with the same unused lowercase project ID. Check that the selected context is local and there are no existing resources or external configuration overrides for that name.

```text
docker compose -p LAB -f compose.yaml config --quiet
docker compose -p LAB -f compose.yaml --profile verify config --services
docker compose -p LAB -f compose.yaml up --wait --wait-timeout 45 web
docker compose -p LAB -f compose.yaml ps -q web
docker compose -p LAB -f compose.yaml run --rm --no-deps probe
```

The one-shot seed writes a UUID only if missing. The web service reads it from a read-only mount. A profiled probe fetches it through service DNS on an internal network. Save the web container ID and the UUID. The lab has no published ports or host binds.

```text
docker compose -p LAB -f compose.yaml -f override.yaml config --quiet
docker compose -p LAB -f compose.yaml -f override.yaml up --no-deps --wait --wait-timeout 45 web
docker compose -p LAB -f compose.yaml -f override.yaml ps -q web
docker compose -p LAB -f compose.yaml -f override.yaml run --rm --no-deps probe
```

Expect a **new container ID and the same UUID**. If the record changed, inspect project identity and storage before repeating the run. If startup failed, inspect seed exit and web health first. The static server is for this lab only.

After verification, only for this uniquely owned disposable project with the original files, remove the lab including its test volume. Confirm ownership again if interrupted. Do not adapt this cleanup to a production project.

```text
docker compose -p LAB -f compose.yaml -f override.yaml --profile verify down --volumes
```
