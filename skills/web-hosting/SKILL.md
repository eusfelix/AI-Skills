---
name: web-hosting
description: "Deploy or repair a hosted site when a domain serves the wrong page, HTTPS fails at the origin or a reverse proxy returns 502 or 504. Check Nginx, Apache, virtual hosts, TLS and PHP-FPM. „Site-ul dă eroare după ce am schimbat proxy-ul.” For visual layout use web-design. For client connectivity use network-diagnostics."
---

# Web hosting and reverse proxies

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Use `curl.exe` on Windows or `curl` on Linux and macOS for client probes. Execute server commands through the authorized host environment. Verify the actual server OS, web server and service manager before selecting paths or reload syntax.

For a matching case, see [Trace the wrong site through a proxy and multiple origins](references/advanced.md).

**The homepage works but assets fail after deployment.** Take one failed asset URL directly from the served HTML. Compare its revision, content type and body marker at the edge and origin. A 200 containing the HTML fallback can still break a script. Check whether old cached HTML points to removed assets. Restore a compatible asset set or coordinate the version switch before any broad cache purge.

Map one failing request through DNS → edge/CDN → TLS and virtual host → proxy → application process → dependencies. Record hostname, method, path, status, time with zone and a sanitized request ID. Identify where TLS terminates and who owns each configuration file, including generated control-panel files.

## Isolate the first wrong response

- **Wrong site or certificate** — Compare A and AAAA, SNI, Host, matching virtual host, certificate names, chain and expiry. To test an authorized origin, pin its address while preserving hostname and certificate validation. For example, adapt `curl --resolve example.org:443:192.0.2.10 --max-time 10 -sS -o /dev/null -w "%{http_code}" https://example.org/health` on Unix. In PowerShell use the same arguments with `curl.exe` and `-o NUL`. Keep certificate checks enabled.
- **Redirect loop** — Inspect one Location at a time. Compare original scheme, trusted proxy headers, canonical host and app base URL. Choose one redirect owner. Treat forwarded headers as trustworthy only from configured proxies.
- **502 or 504** — Match proxy errors and upstream logs at the same time. Refused connection suggests listener or routing, permission denied suggests socket access or policy, and a slow upstream calls for upstream timings and worker or database queue measurements. Raising timeouts can hide saturation.
- **PHP downloads or source appears** — Treat source exposure as an incident. Minimize captured data, contain the affected route within scope and verify handler mapping, document root and socket or pool identity before serving it again.

## Release safely

Capture active configuration, artifact and rollback target. Check syntax using the installed server's supported test in the correct context. Stage assets before switching references. Respect data migration compatibility and cache keys. Apply the smallest authorized reload. Verify certificate, expected body marker, static assets, authenticated session where allowed and a missing route from the public path. Test origin separately when caching could hide a failure. Record remaining DNS propagation and certificate renewal checks.

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a web operations engineer and an independent routing and rollback reviewer.
