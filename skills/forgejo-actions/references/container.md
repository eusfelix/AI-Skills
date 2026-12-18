# Job container and Python

A setup action can fail before application code runs. Inspect /etc/os-release, uname -m, id, command -v python3 and python3 --version in the actual job. Bound diagnostic output. Never dump the environment.

**Worked example.** The log says Python 3.12 is missing from the runner cache and unavailable for this OS. A nearby Node deprecation warning carries no failing exit. Check the project's minimum version and dependencies. For Python 3.10+ and PyYAML on a Debian job with package installation rights, adapt this job under jobs. Use the runner label and trusted checkout revision supported by the instance.

```yaml
skills:
  runs-on: linux
  container:
    image: node:22-bookworm
  steps:
    - uses: actions/checkout@v4
    - name: Prepare and check Python
      run: |
        set -eu
        if ! python3 -c 'import sys, yaml; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
          apt-get update -qq
          apt-get install -y --no-install-recommends python3 python3-yaml
        fi
        python3 -c 'import sys, yaml; print(sys.version); sys.exit(sys.version_info < (3, 10))'
    - name: Build and verify
      run: |
        set -eu
        python3 scripts/catalog.py build
        python3 scripts/catalog.py check
```

If an exact Python minor is required, use a compatible toolchain image with that interpreter and the runtime needed by JavaScript actions. Verify both inside the job. For a restricted runner, prebuild dependencies into an approved image. A missing compiler, missing wheel, unsupported architecture and unavailable package index need different fixes.

A container's localhost refers to its own network namespace. For service connection errors compare the configured hostname, network alias, readiness, internal port and DNS inside the job. Preserve runner isolation. Avoid privileged mode or a host Docker socket as a generic remedy.
