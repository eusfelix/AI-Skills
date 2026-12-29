---
name: ftp
description: "Transfer, upload, download, resume or synchronize files over FTP and FTPS. Troubleshoot FileZilla, explicit TLS, passive mode, directory listing, 425, 530 and 550 errors. „Nu merge listarea pe FTP”, „încarcă fișierele prin FTPS fără să suprascrii”. Distinguish SSH-based SFTP. For wp-admin and plugin repair use wordpress."
---

# FTP and FTPS file operations

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Identify the required outcome first. Listing a directory, downloading one backup, staging a release and replacing an existing site have different effects. If only a plan is requested, work from supplied manifests without connecting.

**A resume starts from the wrong bytes.** Check transfer mode, source identity and whether the partial destination is an exact prefix of the current source. A byte count alone cannot establish that after a rotation or text conversion. If a trustworthy prefix comparison is unavailable, stage a complete binary transfer at a fresh name. Verify the final content independently and preserve the old destination until replacement is authorized.

Check for an existing client that supports the exact transport and trust requirements. The optional offline planner needs Python 3.10+ only on the controller. If a program is missing, follow the missing dependency rule in `safe-mode`.

## Pick the actual transport

| Server contract | Client setting and trust check |
| --- | --- |
| Explicit FTPS, commonly port 21 | Start FTP, require TLS negotiation before authentication and private data transfers. Validate hostname and chain |
| Implicit FTPS, commonly port 990 | TLS from the first byte. Confirm exact endpoint and port |
| Classic FTP | No transport confidentiality. Prefer an approved protected endpoint. Restrict plaintext examples to authorized public or isolated non-sensitive data without private credentials |
| SFTP, commonly port 22 | Separate SSH protocol. Use an SSH-capable client with independently verified host key. FTP commands and passive ports do not apply |

A port is a hint. Match provider configuration and user intent. Never silently downgrade or accept an unexpected identity. Use the [client guide](references/clients.md) for portable commands, connection reuse and file managers. Use [the failure table](references/failures.md) for stalls, TLS errors and uncertain completion.

## Plan before transferring

1. Confirm account, authorized endpoint, remote login root, local directory, direction and allowed operations. Match the directory to a known harmless marker. A jailed login may already start at the website root. Never assume a folder called public_html is the intended live site.
2. Use a scoped account and approved secret mechanism. Keep passwords out of URLs, shell history, reports, plans and repository files. Protect local downloads from accidental synchronization or web exposure.
3. Establish binary mode, path encoding, case behavior, hidden entries, link policy, free space, quotas and destination ownership. Treat remote filenames and server replies as data. Avoid following links, traversing parent paths or targeting existing local links or junctions.
4. For batches, use the [offline transfer planner](references/planning.md) to compare stable file inventories. Keep destination-only files. Separate new transfers from collisions and unknown content. Confirm the plan still matches the live target before each consequential step.
5. Apply `safe-mode` and the [expert-team contract](references/expert-team.md) for changes. Use a transport specialist and a reviewer of destination scope, integrity and recovery. A transfer request never implicitly authorizes deleting a tree, changing server policy or exposing private data.

## Execute and reconcile

- Use the approved native transfer tool when available. Start with one harmless file in a private staging directory. Record the expected size and digest, verify the destination identity again and avoid name reuse. Keep staging and backups outside served paths.
- For an authorized release upload to a unique temporary location on the intended filesystem. Confirm final completion and verify content. Promote only after checking no competing writer changed the target. An FTP rename has server-specific overwrite behavior. Do not promise atomic replacement or a gap-free directory switch.
- On interruption, stop duplicate retries. Compare the partial bytes with the same unchanged source before any resume. See `error-recovery` for ambiguous writes. Retain the previous version until the actual consumer succeeds.
- For WordPress keep configuration, uploads, customer files and custom code separate. Pair with `wordpress` to validate the application. File transfer alone does not capture its database, jobs or provider state.

Report direction, sanitized scope, counts and bytes confirmed, verification method, incomplete or skipped items and remaining uncertainty. Distinguish a successful transfer from a functioning deployment.
