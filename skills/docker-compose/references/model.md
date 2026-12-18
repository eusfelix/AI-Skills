# Reconstruct the effective project

Use the deployment's actual prefix. This example assumes two known files, one reviewed environment file and an explicit project. Replace each placeholder. Keep credentials outside command arguments and reports.

```text
docker compose -p PROJECT --env-file ENVFILE -f BASE -f OVERRIDE config --quiet
docker compose -p PROJECT --env-file ENVFILE -f BASE -f OVERRIDE config --services
docker compose -p PROJECT --env-file ENVFILE -f BASE -f OVERRIDE config --images
docker compose -p PROJECT --env-file ENVFILE -f BASE -f OVERRIDE ps -a
```

Include the actual profiles and project directory if set. Compare the selected container's `com.docker.compose.project` and `com.docker.compose.service` labels to the intended scope. A successful validation proves syntax and model consistency only. A complete render, environment dump or inspect can disclose credentials. Review sensitive differences privately.

## Review and author the model

- **Project identity.** Check explicit -p, COMPOSE_PROJECT_NAME, top-level name and the directory-derived default. A checkout rename can create an unrelated stack. Check exact volume and network names, including custom names and external resources.
- **File order.** For multiple -f files resolve relative paths from the first file's base unless the project directory is overridden. YAML anchor merges and cross-file Compose merges happen at different stages. Review interpolation in each file before merge. Check the rules for include separately.
- **List changes.** Compare final ports by IP, target, published port and protocol. An override adding a loopback mapping can leave an earlier public mapping intact. For volumes check the container target. Use supported `!override` or `!reset` only with a compatible parser, or change the owned base. Recheck the rendered model and actual bindings.
- **Interpolation versus runtime.** The invoking shell can override .env interpolation. A project .env alone does not inject every value into a service. Check command-line overrides, service environment, env_file and image defaults separately. Use required-variable expressions for mandatory public settings. Use `$$` when a dollar sign needs to reach the container and verify whether a shell actually expands it.
- **Secrets.** Grant a secret only to its consumers. Check the image supports file input, the effective path, readability as the runtime UID and application reload behavior. A file mount alone does not configure the application. Do not copy secrets into an image or publish rendered config.
- **Profiles.** Targeting a profiled service can run it and its dependencies without enabling all peers in that profile. Test default and intended profile sets. Keep migrations and debug tools out of normal startup unless explicitly required.
- **Isolation.** Separate front and data networks. Publish only required ingress ports on the intended interface. Avoid a fixed container_name for replicated services. Account for port conflicts, state sharing and single-writer rules before scaling.

[Compose CLI](https://docs.docker.com/reference/cli/docker/compose/) · [Merge rules](https://docs.docker.com/reference/compose-file/merge/) · [Interpolation](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/) · [Profiles](https://docs.docker.com/compose/how-tos/profiles/) · [Secrets](https://docs.docker.com/compose/how-tos/use-secrets/)
