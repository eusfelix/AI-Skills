# Bounded Windows discovery

For an authorized diagnosis choose relevant reads on the affected Windows machine. Keep paths, account names and event data private. Skip unavailable modules. On older releases use supported local management tools or supplied exports rather than installing software as a probe.

```powershell
$PSVersionTable | Select-Object PSVersion, PSEdition
Get-Command Get-CimInstance, Get-WinEvent, Get-NetIPConfiguration -ErrorAction SilentlyContinue
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture, LastBootUpTime
Get-CimInstance Win32_ComputerSystem | Select-Object DomainRole, PartOfDomain, TotalPhysicalMemory
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' | Select-Object EditionID, InstallationType, DisplayVersion, CurrentBuild, UBR
```

Record missing properties as unknown. Compare edition, build and revision with servicing records. Windows 10 and 11 cannot be distinguished reliably by the major kernel version alone. Determine the installed client channel, LTSC or applicable extended support separately. A Server Core host may require approved remote tools or local command-line interfaces.

## Establish a timeline

```powershell
$since = (Get-Date).AddHours(-2)
$filter = @{LogName='System'; StartTime=$since; Level=1,2,3}
Get-WinEvent -FilterHashtable $filter -MaxEvents 60 | Select-Object TimeCreated, ProviderName, Id, LevelDisplayName, RecordId
```

Adapt the window and provider to the incident. Include informational events if relevant. Distinguish no matching records from denied access, an unavailable channel or expired retention. Preserve original timestamp and time zone. Inspect selected messages locally and redact personal or sensitive content. Never clear logs to verify a fix.

## Remote management

Check the authorized endpoint, target identity, DNS, transport, certificate or Kerberos trust, listener, firewall scope, time, session configuration and effective role. A successful TCP handshake is not an authenticated administrative session. Separate a first-hop login problem from a second-hop access failure to another server. Avoid broad TrustedHosts changes, disabled certificate checks or credential delegation as a default remedy.

For Server Core use the existing management platform or supported SConfig and PowerShell commands. For PowerShell 7 distinguish native modules from Windows PowerShell compatibility imports. Confirm a module works on the executing host and avoid serializing credentials into scripts or histories.

[Server Core](https://learn.microsoft.com/en-us/windows-server/administration/server-core/server-core-manage) · [WinRM security](https://learn.microsoft.com/en-us/powershell/scripting/security/remoting/winrm-security) · [PowerShell over SSH](https://learn.microsoft.com/en-us/powershell/scripting/learn/remoting/ssh-remoting-in-powershell) · [Event filters](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.diagnostics/get-winevent)
