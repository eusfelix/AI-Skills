# Trace the wrong site through a proxy and multiple origins

A domain displays a neighboring site intermittently. Use a harmless public path with an expected, non-sensitive marker. Keep credentials and personalized responses out of diagnostics.

- Compare the public response across affected routes. Record resolved endpoint, requested host, certificate identity, redirect target, cache status and request ID. Follow each redirect as a separate hop.
- With authorized origin visibility, compare each backend using the intended TLS server name and HTTP host for that hop. A test to a bare IP may select the default virtual host.
- If only one backend differs, compare effective virtual host precedence, document root, release symlink and upstream pool. If all origins agree but the edge differs, check proxy routing, forwarded host policy and cache key isolation.
- If private content appears across tenants, stop sampling, preserve minimal evidence and escalate containment. Avoid broad cache purges that destroy evidence or create a traffic spike.

Verify the repaired route through the public name, the affected backend and a neighboring test hostname. Check fresh and cached responses separately.
