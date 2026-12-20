# Recover access without losing evidence

Identify when the request stops. Correlate an actual failing request with the origin log and deployment timeline. Use a sanitized reproduction in staging whenever feasible. Keep private debug records outside public paths, suppress visitor-facing errors and remove temporary diagnostics after the check.

| Symptom | Discriminating observation | Narrow response |
| --- | --- | --- |
| 502 or 504 on all PHP routes | Compare static response with PHP worker and upstream logs | Hand upstream failures to web-hosting. Avoid reinstalling WordPress |
| Fatal after extension update | First relevant stack frame, PHP version, dependency and exact release | Test Recovery Mode or isolate the implicated component in a clone |
| Persistent maintenance message | Check live updater, host deployment, lock owner and filesystem timestamps | Reconcile incomplete packages first. Remove a stale maintenance marker only after proving the writer stopped |
| Database connection error | Separate network/service availability, account access, database name, prefix and table health | Check through the approved hosting interface. Do not rewrite credentials or run table repair by default |
| Admin loop after domain or TLS change | Compare public URL, core URL, proxy TLS signaling, cookie scope and redirects hop by hop | Correct the authoritative setting, then invalidate only affected cache entries |
| Front page works, internal links fail | Compare plain and pretty links, rewrite configuration, site path and server type | Check Apache rules versus actual Nginx routing before any rewrite flush |
| Uploads or upgrades fail | Check effective worker identity, temporary directory, quotas, ownership and upload limits | Restore narrowly required access. Avoid blanket permission changes |
| Scheduled actions lag | Compare due events, external scheduler, loopback, queue failures and duplicate workers | Fix the scheduler owner. Reconcile already processed work before another run |

## File-only recovery after a plugin update

1. Verify the affected site root and actual content directory using approved records. A shared account can contain multiple installations. Locate the exact plugin version, previous package and any persistent state kept in its directory. Prefer a working recovery link or dashboard if available.
2. If the stack implicates a specific plugin, check dependencies, network activation, checkout and payment impact. A must-use loader or custom drop-in may still load the failing code. Missing database access limits confidence about migrations.
3. With authorization and a recoverable copy, isolate just that plugin by a reversible directory rename to a unique sibling when appropriate. Keep private backups outside the web root. Record both names. A rename can stop normal loading while files remain publicly reachable. Never treat it as security containment or a fix for a vulnerable release. Stop if multiple sites or critical functions would be affected outside scope. Never rename the entire content tree as a first step.
4. Test the original route and admin access. A recovery supports the diagnosis. If unchanged, preserve evidence and reverse only the confirmed change where safe. Check for additional fatal errors, the active theme, must-use code and object cache.
5. Reinstall a compatible trusted release through the owning mechanism. Verify filesystem, actual activation state and any database migration separately. Renaming a directory back does not guarantee reactivation. Check checkout, callbacks and scheduled tasks before closure.

If compromise is suspected, switch to the [incident workflow](security.md) before changing evidence. Consult the [WordPress troubleshooting FAQ](https://wordpress.org/documentation/article/faq-troubleshooting/) for supported recovery options.
