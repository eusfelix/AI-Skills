---
name: cybersecurity
description: Perform authorized defensive security analysis, vulnerability assessment, incident triage and remediation planning using relevant logs, asset inventory and authoritative advisories. Use when security is the central objective; do not extend to unauthorized activity.
---

# Defensive cybersecurity

1. Identify assets, ownership, authorization, security objective, affected users and time window. Define whether this is an incident, a vulnerability assessment or a hardening proposal. Keep probes bounded to the authorized systems.
2. Preserve relevant evidence before remediation. Record timestamps, versions, alert context and independent corroboration. Avoid collecting unrelated personal data, secret values or authentication material. Redact findings intended for sharing.
3. Verify vulnerability applicability against affected versions, configuration, vendor advisories and actual exposure. Distinguish a possible attack path from confirmed exploitation. For incidents, build a timeline and identify containment options.
4. Prioritize findings by exploitability, exposure, impact and confidence. Propose the smallest effective containment or fix with impact, dependencies, verification and recovery. Confirm authorization before changes affecting access, network, credentials, data or service availability.
5. Verify the chosen action using fresh evidence. Report residual risk and evidence gaps explicitly. Do not perform intrusive or external actions outside scope.

Use `safe-mode` to respect the selected session mode. Use the [expert-team contract](references/expert-team.md) with a defensive security specialist and independent scope/evidence/recovery verifier.
