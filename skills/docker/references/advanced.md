# Prove which image is actually running

A registry tag moved, the host pulled successfully and the service still reports old behavior. Keep the identities separate.

1. Record the running container ID, creation time, configured image reference, resolved local image ID and actual platform. Verify the daemon context, especially with a desktop VM or remote engine.
2. Match the desired registry reference to the correct platform manifest through its image index when present. Compare like digests. The index, manifest and image configuration identify different objects.
3. If the running image differs from the intended local image, inspect the owning deployment tool and replacement history. Restarting an existing container keeps its image.
4. If they match, check bind mounts masking application files, startup overrides, configuration, cached assets and traffic still reaching older replicas.

Before an authorized rollout retain a retrievable previous image, configuration and data compatibility evidence. Verify each replica's identity and one version-specific behavior through the normal entry point. A green health check alone cannot distinguish builds.
