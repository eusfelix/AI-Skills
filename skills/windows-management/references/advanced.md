# Diagnose a setting that returns after every refresh

A local change appears successful and later disappears. Trace the effective setting under the affected identity on the correct Windows edition, build and role.

1. Record the observed behavior, user versus computer scope, process identity, session type and policy refresh time. An elevated administrator session can differ from a service account or a remote desktop user.
2. Compare applicable local policy, domain policy results, device management reports, application policy and scheduled configuration tools. Look for actual application events and precedence for this setting. Avoid assuming one universal winner.
3. Separate a stored value from the value the running process consumed. Check architecture-specific views where relevant, pending sign-in, service reload and reboot requirements.
4. If the setting reverts, identify the managing source and its assignment scope. Preserve the previous policy and targeting before an approved change. Avoid fighting central management with repeated local writes.

Validate on a representative pilot in the original identity after refresh and any required lifecycle event. Confirm an excluded control device remains unchanged before wider rollout.
