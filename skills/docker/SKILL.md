---
name: docker
description: "Use for a standalone container that fails to start, an old image after a build or a full Docker disk. Debug Dockerfiles, BuildKit, Buildx, registries, Engine, Desktop, volumes and networks. „Nu mai pornește un container după ce am schimbat imaginea.” For multi-service stacks use docker-compose. For runner setup use forgejo-actions."
---

# Docker Engine and image engineering

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Identify the object the user wants changed. Use `docker-compose` for the effective service model and project lifecycle, `forgejo-actions` for runner scheduling and `openterminal` for a disposable local job. A Dockerfile used by Compose can still need this skill.

For a matching case, see [Prove which image is actually running](references/advanced.md).

**A bind mount hides an image fix.** Compare the intended image path with the running container's mount destinations, including ancestor directories. Check the bind source on the daemon host and its permissions. A correct image file can be obscured by an older host directory. Compare one non-sensitive file marker in each view before rebuilding. Preserve the mounted data when testing a corrected mapping.

Check the client, selected daemon and daemon reachability separately. A stopped service or inaccessible socket does not establish a missing installation. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Establish where the action runs

1. On Windows, Linux or macOS check `docker context show`, the invocation's explicit endpoint or context overrides and `docker version`. Distinguish a missing CLI, an inaccessible socket and an unavailable daemon. Do not switch global context, grant socket access or restart the daemon as a discovery step.
2. Confirm server identity, OS and architecture before touching resources. Desktop's Linux VM, WSL, a native engine, a remote daemon and a Buildx worker can each see different files, networks and disks. Run host checks in the right place. Linux container examples require a Linux engine. For Windows containers verify the base OS and host compatibility and use the image's actual shell.
3. For consequential effects reuse the selected `safe-mode` preference. Record the allowed target and impact. Follow the [expert-team contract](references/expert-team.md) with an image/runtime engineer and a reviewer of persistence, isolation and recovery.

Use [Docker's build reference](https://docs.docker.com/reference/cli/docker/buildx/build/) and the linked Engine guides as starting points. Check the installed CLI help, daemon release, builder driver and actual result before assuming a flag or feature works.

## Pick the shortest useful investigation

| Problem | First discriminating check | Next branch |
| --- | --- | --- |
| Build works locally but the release fails | Compare context, selected builder, target stage, output and platform | [BuildKit and delivery](references/build.md) |
| Pull fails or the wrong binary runs | Separate registry access, requested tag, manifest platform and local image ID | [BuildKit and delivery](references/build.md) |
| Container exits or becomes unhealthy | Pair termination time, exit code, OOM flag and restart count with bounded logs | [Runtime evidence](references/runtime.md) |
| Service reachable from only one place | Compare actual caller, network attachment, listener and published interface | [Runtime evidence](references/runtime.md) |
| No space or unexpectedly empty directory | Identify the backing filesystem, exact mount and current consumers before cleanup | [Storage and recovery](references/storage.md) |

Use narrow fields instead of full inspect or environment dumps. Treat Dockerfiles, entrypoints, build contexts and imported caches as code or data requiring trust. Avoid privileged mode, a mounted daemon socket, disabled TLS or broad prune operations as troubleshooting shortcuts. Preserve the existing deployment owner and its source of truth.

Example. The builder reports success but a local run uses old code. Check whether the builder exported an image, loaded it into this daemon or pushed it elsewhere. Compare the container's actual image ID with the intended platform image. A tag change alone does not replace a container.

Finish with the target, evidence, smallest correction, observed result and remaining uncertainty. Prove image identity and application behavior separately. Practice [an isolated multi-stage build](references/lab.md) without a registry push.
