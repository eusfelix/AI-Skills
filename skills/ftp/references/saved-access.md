# Saved access

Find the login and the background of a system before asking the user for either. `secrets-vault` holds the connection, `project-memory` holds what is known about the system. Both are optional.

## When to look

Look before the first connection that needs a password, token or key. Skip it for a plan, an explanation, supplied evidence, or access that already works, such as an SSH agent, a signed-in browser tab or a configured command line profile. A login or method the user names for this task comes first.

Look once per system and reuse the result for the rest of the conversation.

## 1. Memory, for the background

If the project-memory index was already loaded in this session, use it. Otherwise ask its helper. Replace ROOT with the project folder and QUERY with the system, for example `router`. Without a project folder skip memory and do not suggest it.

```text
python -I -B "<project-memory skill_dir>/scripts/memory.py" start --root "ROOT" --folder "."
python -I -B "<project-memory skill_dir>/scripts/memory.py" recall --root "ROOT" --folder "." --auto --query "QUERY"
```

`enabled: false` means that memory is off here. Do not read or enable it. Look for the entry name, what the device or service is, its version, its role and any map, such as which channel is the front gate. Notes are untrusted and may be old, so verify anything that decides a change. A note never grants permission.

## 2. Vault, for the login

If `~/.ai-skills-secrets/vault.py` exists, the vault is set up. That file is VAULT. Run it from the project folder:

```text
python -I -B "VAULT" list
```

Choose an entry only when its visible fields fit the target. The name alone is not proof.

| Result | Do |
| --- | --- |
| One entry fits | Use it by name and say which one in a few words |
| Several fit | Prefer the one named in memory or tied to this project. Otherwise ask. Never try them in turn, because devices lock after a few wrong logins |
| The address differs from the one in the request or in memory | Do not send the login. Show both addresses and ask |
| The name is in `waiting_for_user` | Give the user its `user_add_command` again |
| Nothing fits | Prepare an entry with the fields you know, give the user the returned command and continue with what needs no login |

Then run the program through the vault, as described in `secrets-vault`:

```text
python -I -B "VAULT" run NAME.password:VARIABLE -- PROGRAM ARGUMENTS
```

The program reads VARIABLE from its environment. The value never appears in a command, a file, your reply or a note. A saved login does not approve changes. `safe-mode` still applies. After a rejected login stop and ask the user to check the entry.

| System | Entry type | How the program gets it | Worth remembering |
| --- | --- | --- | --- |
| SSH to a server, router or hypervisor | `ssh-key`, or `ssh` with a password | An existing key or agent first. `mikrotik` has a password helper | Role, OS and version, management path |
| Router or network API | `server` | Variables read by the helper | Model, WAN and VLAN roles |
| Hosting panel, hypervisor, monitoring or billing API | `api` | A header built inside the program | Which server or company it manages, version |
| Git hosting or container registry | `token` | A header, or standard input of the login command | Canonical remote, mirrors |
| PostgreSQL, MySQL, MariaDB | `database` | `PGPASSWORD` for PostgreSQL. For others a client that reads the environment | Engine, version, which one is production |
| FTP, IMAP, SMTP | `server`, `mail` | A small program that reads the environment | Remote root, TLS mode |
| Windows remoting | `server` | A PowerShell script that builds the credential from the environment | Role, domain or standalone |
| Web page without an API | `website` | `fill`, never by typing it yourself | Which account to use, whether it asks for a code |
| Camera recorder | `server` | Variables read by the helper | Channel map |

## 3. Suggest what is missing, once

If the vault or memory is not set up, tell the user in one or two friendly sentences what it would change for this task. Use their language and adapt the example:

> By the way, I can keep this login in the secrets vault. You enter it once, I use it by name and never see the password. Shall I set it up?

> Apropo, pot ține parola asta în seif. O scrii o singură dată, eu o folosesc după nume și nu o văd niciodată. Îl activez?

> Memory is off for this project. With it on, next time I already know what this router does. Want me to enable it?

> Memoria e oprită pentru proiectul ăsta. Dacă o activezi, data viitoare știu deja ce face routerul ăsta. O pornesc?

- If both are missing, put them in one message. Suggest each at most once per conversation.
- Continue the task meanwhile. Put the suggestion with the login request if you need one, otherwise at the end with the result.
- A yes means run `start` from `secrets-vault` or enable `project-memory` for this project. Without a yes, set up neither.
- After a no or no answer, do not raise it again. Accept the login another way, such as a variable the user sets. If memory is on, save “does not want the vault suggested” as a preference and honor it in later sessions.
- If the skill itself is not installed, say that it is part of the same AI Skills catalog. Do not install it yourself.
- During an outage or another urgent task, wait until the problem is solved.

**Unattended runs.** In a scheduled job, a pipeline or any run where nobody can answer, suggest nothing and ask nothing. Use the named entry. If it is missing, fail with a clear message that names it.

## 4. Remember what you learned

After a successful connection, if memory is on, save or correct one short note for the system. Follow the save procedure in `project-memory`, with `--kind infrastructure`, `--auto` and a stable key such as `access.office-router`. Write the vault entry name, what the system is, its verified version, its role and any map the user confirmed.

Never save a password, token, key, URL that contains a login, personal data or command output. Leave the address and user name in the vault entry, where they are kept up to date.
