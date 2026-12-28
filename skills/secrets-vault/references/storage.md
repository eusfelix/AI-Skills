# Storage and limits

Each entry is one file under `.ai-skills-secrets` in the user's home directory, for example `secret-HOMEASSISTANT.json`. Global entries are used by all projects of that OS account. Entries tied to a project are in `projects/ID`, where the ID is derived from the folder path, with the path kept in `project.json`. Entries saved before project support are global. It is separate from project memory, which stores readable text and must never hold credentials.

| System | Protection at rest |
| --- | --- |
| Windows | Encrypted with [DPAPI](https://learn.microsoft.com/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) for the current account on this computer |
| Linux as root with systemd 250+ | Encrypted with the host key through [systemd-creds](https://manpages.debian.org/trixie/systemd/systemd-creds.1.en.html). The key is on the same machine, so this protects copies of the vault, not a stolen system disk |
| Linux as a normal user, macOS | **Not encrypted.** Owner-only file and directory, readable by root. Use FileVault or LUKS |

Only secret fields are encrypted. Visible fields such as the host, port, user name and key path are readable text, and the agent can see them. A URL with a user name, password or query string is refused, because it could hide a credential in a visible field.

Start reports the method in use. A master password or a locked macOS Keychain would stop unattended jobs or show a prompt, so neither is used.

- An encrypted vault normally cannot be read by another account or computer. A forced password reset on Windows can also make it unreadable. Keep the ability to issue a new token. The vault is not a backup. Exclude it from synchronization, Time Machine and unencrypted backups.
- The helper refuses a home directory inside a Git repository, linked storage and, on Linux and macOS, permissions open to others. Do not weaken a check to continue.
- The project limit is a guard against mistakes. It relies on the current folder or the `--project` argument, which any program can choose. Encryption is the same for all entries.
- After a project folder is renamed, its entries no longer match. Find the old ID with `list --all`, then run `move NAME --project ID --to-project "NEW ROOT"`.
- Names are stored in uppercase with underscores, so `my-router` becomes `MY_ROUTER`. Names that alter process startup, such as PATH, are refused. Secret fields have 4 to 4096 printable characters on one line. For a private key store the path to its file and, if needed, its passphrase.
- Deleting an inbox file does not erase it from snapshots or the physical disk.
- Output masking covers the exact value, Base64, URL and JSON forms and the Base64 of a stored user and password pair. It misses fragments, hashes and other transformations.
- Scan covers current files up to 5 MiB. It does not read Git history, archives or files changed later.
- The log keeps times, names, program names and exit codes. It holds no values or arguments and any program of the same user can edit it.
- Programs see a pipe instead of a terminal, so output may lose color or arrive later. A background process that keeps output open also keeps run waiting.

For several people, central revocation or audit, use a real secret manager. For isolation from the agent itself, run the job under a different account that the agent cannot access.
