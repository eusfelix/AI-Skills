# Identity, effective policy and connectivity

## Locate the failing boundary

| Symptom | Evidence | Pitfall |
| --- | --- | --- |
| One user fails on every workstation | Account state, sign-in reason, group membership, policy scope and profile source | A password reset may not address device or conditional access policy |
| All users fail on one device | DNS, clock, device registration, machine policy, network reachability and recent updates | Domain rejoin is disruptive and changes identity relationships |
| Settings revert after policy refresh | Winning GPO, OU links, scope and security filtering, MDM assignments, check-in time and conflict state | Editing the local registry can mask the owner temporarily |
| RDP fails | Client route, gateway, listener, relevant firewall profile, certificate, NLA, sign-in rights, session limits and RDS role | An open port alone does not establish logon rights |
| SMB path fails as a service | DNS and share path, service identity, effective share and NTFS permissions, delegation and SMB policy | Interactive mapped drives and cached credentials are different contexts |

For a GPO issue compare the affected user's results and the machine scope. Use a session that actually represents that user. Computer scope may require elevation. Avoid publishing full results.

```powershell
gpresult.exe /scope user /r
gpresult.exe /scope computer /r
```

Check AD and Entra registration separately from MDM enrollment. Compare the setting, affected identity, assignment filters, last successful check-in and provider-specific diagnostic events. Do not assume one universal precedence between MDM and Group Policy.

## Domain controller branch

Identify domain, site, authoritative DNS, replication partners, SYSVOL availability, time source and recent topology changes. Use existing diagnostics or tightly scoped diagnostic reads on approved systems. With the appropriate tools, inspect the affected DC's inbound replication via `repadmin.exe /showrepl DCNAME`. Correlate partner, naming context, last success and error. Analyze DNS, time, transport and authentication separately. Review the selected dcdiag test's behavior before running it.

Do not force replication, repair trust, seize roles, restore a directory snapshot or demote a controller as a generic fix. Establish healthy replication partners, valid recovery material and the supported AD recovery procedure. A member-server procedure may be invalid on a DC. Validate authentication, DNS and replication from more than one relevant site after a change.

[Resultant policy](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/gpresult) · [Intune](https://learn.microsoft.com/en-us/troubleshoot/mem/intune/device-configuration/troubleshoot-policies-in-microsoft-intune) · [AD replication](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/diagnose-replication-failures) · [DCDiag](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/dcdiag) · [RDP](https://learn.microsoft.com/en-us/windows-server/remote/remote-desktop-services/troubleshoot/rdp-error-general-troubleshooting) · [SMB](https://learn.microsoft.com/en-us/windows-server/storage/file-server/troubleshoot/troubleshooting-smb)
