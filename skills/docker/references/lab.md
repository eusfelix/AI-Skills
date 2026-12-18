# Isolated build exercise

Copy just the [Dockerfile](../examples/Dockerfile) and [input file](../examples/message.txt) to a fresh directory. Work there with a trusted local Linux engine, BuildKit and a local builder. Confirm the public Python base is acceptable or supply an approved equivalent with `--build-arg BASE=IMAGE`. A build may fetch its base even with networking disabled for build steps. Use a unique lowercase tag in place of LABTAG and verify it is unused.

```text
docker buildx build --network=none --load --tag LABTAG .
docker run --rm --pull=never --read-only --network=none --cap-drop=ALL LABTAG
```

Expect READY. The final stage copies the tested artifact, checks its numeric user and verifies the build input is absent. In the scratch copy change the input to broken and build again with a different unused tag. Expect a failed assertion in the test stage. Never run the previous tag as evidence that the failed build succeeded. Restore the scratch input and repeat.

Remove only the tag created by this exercise with `docker image rm LABTAG` after confirming ownership. Keep shared base layers and unrelated build caches intact. This is a pipeline exercise, not a production image recommendation.
