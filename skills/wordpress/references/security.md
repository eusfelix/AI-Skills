# Known vulnerabilities, integrity and incident recovery

## Match published advisories to real components

Use owner-provided inventories, authorized administrative records and published advisories. Work offline when asked and date every conclusion. Do not send private URLs, package archives, customer records or full configuration to a lookup service. This workflow covers defensive remediation of documented issues. It requires no exploit attempts.

1. For each installation record the precise publisher, product slug, edition, version and build, deployment source, enabled features and activation scope. Separate core, plugins, themes, parent themes, must-use code, drop-ins and bundled libraries. Include inactive installed components. Confirm the runtime and all replicas match the inventory.
2. Start with [WordPress security releases](https://wordpress.org/news/category/security/), the affected vendor's advisory and release notes. Cross-check [Wordfence Intelligence](https://www.wordfence.com/threat-intel/vulnerabilities/) and [Patchstack](https://patchstack.com/database/). For a published CVE use [CVE records](https://www.cve.org/) and the `cve-research` workflow. Record advisory ID, exact URL, retrieval date and revisions. One issue can have several IDs. Some issues have no CVE.
3. Match affected and excluded ranges exactly, including whether the boundary is inclusive. Separate maintenance branches, forks, vendor backports and premium editions. Record prerequisites from the advisory and compare them to existing configuration evidence. A display name, inactive status or scanner alert alone cannot settle applicability.
4. Classify each component as affected, outside the documented scope with evidence, remediation verified for this advisory, or unresolved. Keep absent coverage, unsupported products and contradictory sources visible. Never classify an unlisted custom plugin as secure.
5. Prioritize credible compromise first. For patch scheduling consider reported exploitation, access requirements, exposure, business impact, available fixed releases and mitigation urgency. A severity score alone cannot decide the order. Include owner, deadline and the next check for unresolved items.

## Verify integrity without losing evidence

Where vendor lookups are authorized, run trusted tooling against a known install or isolated copy. Inspect installed WP-CLI help first.

```text
wp --path="<root>" core verify-checksums --version=<release> --locale=<locale> --include-root
wp --path="<root>" plugin verify-checksums --all
```

[Core checksums](https://developer.wordpress.org/cli/commands/core/verify-checksums/) require matching release and locale. [Plugin checksums](https://developer.wordpress.org/cli/commands/plugin/verify-checksums/) may be unavailable for private, premium or custom builds. Separate unavailable reference, unexpected file, missing file and content mismatch. Compare with authenticated release artifacts or a trusted build. Preserve differences before replacing anything. Check uploads, configuration, administrative changes and active scheduled tasks separately. Successful package verification cannot establish database or account integrity.

## Fix and prove

- Stage a supported vendor fix following the [release procedure](release.md). Verify backup recovery, compatibility and functional tests. If no compatible fix exists, consider a documented vendor mitigation, isolating the affected function, or replacing the component with a maintained alternative. Check dependencies and data retention first. Set an expiry on temporary mitigations.
- Confirm the deployed and running version on each instance, recheck relevant configuration, repeat the original defensive check, test the user journey and monitor fresh errors. Distinguish a mitigation from a verified fix. Use [WordPress hardening guidance](https://developer.wordpress.org/advanced-administration/security/hardening/) to review least privilege, access protection, update ownership, trusted packages and recovery readiness.
- For a suspected incident, engage `cybersecurity`. Preserve a protected snapshot and redacted timeline. Coordinate containment, assess other sites sharing the account and pause routine deployment. From a trusted environment restore or redeploy verified clean components, reconcile newer business records, address the entry condition and review privileged identities. Coordinate session invalidation and rotation of affected credentials with dependent services. Verify ownership and monitor for recurrence before declaring recovery. Never erase unexplained files as a substitute for investigation.

## Check the evidence offline

Run [the calculator](../scripts/check_patch.py) from this skill directory using Python 3.10+ (`python3` or `py -3` where appropriate).

```text
python -B scripts/check_patch.py examples/patch.json
```

Use [synthetic data](../examples/patch.json) as a template. Supply one row per already assessed component and advisory. Use opaque IDs that include the site or instance when needed. Mark same_line true only for a documented single numeric release line where later versions retain the fix and missing trailing zeroes are equivalent. Use null for unknown versions. Mark forks, multiple affected ranges, pre-releases and vendor-specific orderings for review.

The example targets 2.10.1 but still runs 2.9.9. Keep the advisory open. A matching theme cannot compensate. Exit 0 means the supplied evidence is internally consistent, 1 means outstanding blockers, 2 means invalid input. No vendor lookup, vulnerability discovery, runtime check or authorization occurs. An empty blocker list covers only the supplied rows and cannot prove inventory completeness.
