---
name: cybersecurity
description: "Use for defensive incident triage and hardening. Investigate a suspicious login, account compromise or unexplained security alert using authorized logs. „Avem o alertă de securitate după o conectare suspectă.” For published vulnerability impact and fixed versions use cve-research."
---

# Defensive cybersecurity

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Identify the affected OS independently of the workstation. Use authorized Windows Event Logs, Linux journal or syslog, or macOS unified logs as applicable. Preserve original timestamps and record collection scope and access gaps.

For a matching case, see [Distinguish a false positive from an unresolved account incident](references/advanced.md).

**Distinguish policy delivery from protection.** For a defensive rollout reconcile eligible assets against enrolled, online, policy-received and effective-state counts using stable IDs. Separate exceptions from devices with stale telemetry. Validate one authorized benign control per distinct platform using the approved verification method. Escalate inconsistent results without weakening the control or collecting raw credentials.

## Triage before containment

Start a short timeline in a common time zone. Keep original timestamps, clock skew and source. Identify the affected identity or asset, the relevant interval and whether harm is ongoing. Preserve scoped evidence with access controls. Prioritize authorized containment when delay increases harm.

| Observation | Corroboration | Decision boundary |
| --- | --- | --- |
| Failed logins spike | Success records, identity provider challenge outcomes, user activity and audit log changes | Separate failed attempts from account misuse |
| Alert names a package | Installed build, vendor backports, enabled component and vendor bulletin | Record affected, unaffected or unconfirmed with evidence |
| Unexpected configuration change | Change ticket, deployment identity, before/after state and dependent access | Preserve the change history and confirm ownership before reverting |

Example. An alert predates the patch and the scanner uses an upstream version string. Verify the vendor's exact patched build, running process and scan timestamp. Reassess the active deployment. Report remaining exposure if the process still uses the old build.

## Close the incident

1. Identify assets, ownership, authorization, security objective, affected users and time window. Define whether this is an incident, a vulnerability assessment or a hardening proposal. Keep probes bounded to the authorized systems.
2. Preserve relevant evidence before remediation. Record timestamps, versions, alert context and independent corroboration. Avoid collecting unrelated personal data, secret values or authentication material. Redact findings intended for sharing.
3. Verify vulnerability applicability against affected versions, configuration, vendor advisories and actual exposure. Distinguish a possible attack path from confirmed exploitation. For incidents, build a timeline and identify containment options.
4. Prioritize findings by exploitability, exposure, impact and confidence. Propose the smallest effective containment or fix with impact, dependencies, verification and recovery. Confirm authorization before changes affecting access, network, credentials, data or service availability.
5. Verify the chosen action using fresh evidence. Report residual risk and evidence gaps explicitly. Do not perform intrusive or external actions outside scope.

Use `safe-mode` to respect the selected session mode. Use the [expert-team contract](references/expert-team.md) with a defensive security specialist and independent scope/evidence/recovery verifier.
