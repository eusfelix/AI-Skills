# Repository instructions

The `skills` directory is the authoritative source. Support agents on Windows, Linux and macOS. Separate controller requirements from target commands. Prefer portable runtimes, quoted paths and UTF-8. Every domain skill must reference `safe-mode` for consequential actions. Keep each skill portable and selective. Use Agent Skills frontmatter (`name`, `description` and optional standard metadata) and relative links contained within that skill directory. Do not add client-specific permission or model overrides to source skills.

When changing a skill, check the selection and failure scenarios, run `python scripts/catalog.py build` and `python scripts/catalog.py check`, then run `python -B -m unittest discover -s tests` and `node --test tests/portable.test.js`, and review the generated catalogs and plugin manifests. The Forgejo workflow refreshes generated JSON on `main`. Build artifacts in `dist` are disposable and must not be committed.

Skills do not grant permission to access systems or execute sensitive operations. Use the included `safe-mode` skill for consequential actions to honor the user's chosen Safe Mode or Automatic Mode, existing authorization and runtime policy. Keep secrets, private data and internal infrastructure details out of portable skills. Do not publish, install, or alter client configuration unless authorized.

Forgejo is the canonical Git remote for all repository changes. Push authorized updates to Forgejo; its automatic push mirror publishes `main` to GitHub. Leave synchronization to the configured mirror. Do not push to GitHub or trigger synchronization manually.
