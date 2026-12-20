# Prove the exported file came from this run

A conversion reports success but a same-named output already exists. Treat the controller path, sandbox path and downloadable artifact as separate objects.

- Use a fresh, scoped output directory. Record the input size and digest, requested conversion and expected output properties. Keep original input read-only where supported.
- Capture the actual process exit status, diagnostic stream and produced files. A transport success or a final cleanup command can conceal a failed converter.
- Open the new output with an independent reader. Check format, expected page or row count, a known sentinel and any requested language or encoding. An extension and a nonzero size are weak evidence.
- Export through the supported channel. Verify the exported bytes against the new output and confirm the result remains accessible outside the disposable environment.

On interruption distinguish “computed”, “exported” and “validated”. Retry only the missing stage when possible. Keep cleanup scoped to this run and avoid promising a file whose only copy will disappear with the sandbox.
