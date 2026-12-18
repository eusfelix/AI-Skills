# Access, security and automation

## Preserve the management path

Before SSH, firewall, authentication, routing or sudo changes identify the current source address/interface/port, effective user, listening sockets and an independent recovery path. Keep the current session; validate a fresh independent connection before closing it. If no console exists, a tested, scheduled rollback can protect a reversible remote change, but merely mentioning rollback is not sufficient: verify scheduler, exact restore contents, execution privileges and cancellation. Never flush the firewall or apply an unknown ruleset over the only management path.

Inspect who owns firewall configuration: firewalld, nftables, UFW, iptables legacy/nft backend, container runtime or platform management. Use the owner's supported interface; avoid concurrent managers overwriting each other. nftables checks and atomic ruleset load are different operations: syntax validation does not prove access. Include established traffic, IPv4/IPv6 and actual management source in the review. Network-wide symptoms go to `network-diagnostics`; Proxmox firewall/bridges to `proxmox`.

For SSH inspect actual daemon path/version, included configuration, socket activation, service name and `Match` context. Validate with `sshd -t` using the real configuration; evaluate effective options with supported `sshd -T`/connection context where applicable. A successful syntax check does not test keys, PAM, LDAP, MFA or connectivity. Preserve a working key/login before changing authentication. Never bypass unknown host-key verification or print private keys, shadow files or token-bearing environments. Verify expected host keys through existing trusted evidence.

For privilege failures inspect effective identity, groups, path traversal permissions, mount flags, ACLs, capabilities and audit denials. Validate sudoers using `visudo` before installation. Diagnose SELinux labels/policy and AppArmor profile denials rather than turning enforcement off or applying `chmod -R 777`. Temporary diagnostic relaxations, when explicitly warranted, must be narrowly scoped, restored and followed by proof under intended enforcement. Do not auto-generate broad allow rules from all denials.

## Automations with predictable execution

- Identify shell, interpreter, execution user, environment, working directory, scheduler and overlap policy. Prefer existing service/timer management when appropriate; `cron` and systemd have different environments. Use absolute executable paths where the environment is controlled.
- Use argument arrays through available APIs. If a remote shell is unavoidable, transport a reviewed script through a file/stdin with explicit shell and pass data as quoted positional arguments. Do not stack PowerShell, SSH and shell interpolation or build `eval` strings. Treat paths, unit names, URLs and hostnames as untrusted data; account for option injection with validation and `--` where supported.
- Use least privilege, restrictive temporary files, no secrets in argv/logs, deliberate ownership/mode and secret delivery supported by the target. Preserve labels/ACLs when replacing configurations. Make scoped edits to known files; use an atomic replacement where appropriate and validate before reload.
- Bound connect and operation timeouts and noninteractive behavior. Set expected exit codes: a probe's negative result can be useful evidence; transport failure is different. Avoid blanket `set -e`/`pipefail` recipes without reviewing control flow and command availability. Never blindly retry a timed-out mutation.
- Define idempotence and concurrency behavior, then check syntax and run in a disposable fixture or dry-run mode with honest limits before live use. Cleanup tracks only its own resources and preserves useful failure evidence. Do not install agents, fetch-and-run scripts, add repositories or schedule recurring jobs as a side effect of diagnosis.

Official sources checked 2026-10-15:

- [OpenSSH daemon manual](https://man.openbsd.org/sshd): configuration test/effective configuration modes; verify the target's portable OpenSSH build and downstream configuration.
- [RHEL documentation](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9): select the matching release's SELinux, firewall and service guides.
- [Ubuntu AppArmor documentation](https://ubuntu.com/server/docs/how-to/security/apparmor/): policy/profile diagnosis and enforcement states.
