# BuildKit, release images and registry failures

## Start with the actual invocation

Record the build context directory or Git revision, Dockerfile, ignore rules, target, builder driver, supported platforms, non-secret inputs, output and consuming daemon. Inspect `docker buildx ls` and `docker buildx inspect BUILDER`. Bootstrapping a builder can start resources. Confirm the selected builder is authorized to receive the context and secrets.

| Observation | Check before changing anything |
| --- | --- |
| COPY cannot find a file | Resolve paths from the build context. Check filename case, ignore rules including a Dockerfile-specific ignore file, generated outputs and stage aliases. Never widen context to the user's home directory. |
| A small edit reinstalls dependencies | Find the first unexpected miss with a bounded plain-progress log. Copy lockfiles and manifests before frequently edited source. Include all inputs that affect dependency resolution. |
| Cache hit produces stale content | Identify mutable remote inputs and the actual cache key. Refresh the relevant stage or explicit non-secret revision. A secret value change alone need not invalidate a cached step. |
| Local build succeeded but nothing appears in images | Identify the exporter. For a compatible single-platform local test use `--load`. Registry publication needs a separate authorized destination and scope. |
| Pull fails | Distinguish DNS, proxy, certificate trust, registry identity, repository permissions, rate limits, tag existence and supported platforms using the actual daemon or builder. Avoid exposing auth config. |
| Exec format error | Check manifest architecture, binary format, interpreter path, executable bit, shebang and CRLF. Pinning amd64 everywhere can mask an incompatible release. |
| Runtime says file missing although it exists | Check interpreter, dynamic loader, libc/ABI, required shared libraries and mounts hiding image paths. A minimal image may have no shell. |

## Build a verifiable release

1. Use a minimal trusted context. Exclude credentials, private keys, local state and unrelated outputs before upload. Never place secrets in ARG, ENV, copied files or logs. With BuildKit, pass a scoped secret or SSH mount to the specific step. Review what the step writes to artifacts, caches and logs.
2. Separate dependency resolution, compilation, tests and runtime. Use deterministic inputs, locked dependencies and an explicit base-image refresh policy. Cache mounts accelerate downloads. Builds must still work with empty caches. Partition shared caches by trust boundary, architecture and toolchain.
3. Confirm that the release actually depends on a successful test stage. BuildKit can skip unreferenced stages. Copy only required outputs into the final image. Use an appropriate non-root identity, correct ownership, exec-form entrypoint and a graceful shutdown path. Verify writable paths, trust roots and runtime libraries under the intended restrictions.
4. Distinguish build platform from target platform. For amd64 and arm64 choose native workers, supported emulation or explicit cross-compilation. Validate each target's actual executable and dependencies. A manifest entry or emulated run is weaker evidence than a native application check.
5. Check local support for `docker buildx build --check` and run relevant tests. Static checks do not execute the workload. Record base and output digests, platform, source revision, test evidence and requested provenance or SBOM. Inspect only approved registry references using `docker buildx imagetools inspect IMAGE`. Distinguish index digest, platform manifest digest and local image ID.
6. Before rollout retain the previous immutable reference, runtime config, data compatibility and recovery path. After rollout verify the active image and a representative client request. If a pushed tag was mutable, resolve the deployed digest before retrying.

[Multi-stage builds](https://docs.docker.com/build/building/multi-stage/) · [Cache](https://docs.docker.com/build/cache/optimize/) · [Secrets](https://docs.docker.com/build/building/secrets/) · [Platforms](https://docs.docker.com/build/building/multi-platform/) · [Buildx flags and outputs](https://docs.docker.com/reference/cli/docker/buildx/build/)
