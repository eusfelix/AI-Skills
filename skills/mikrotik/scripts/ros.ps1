# RouterOS SSH wrapper. Node carries JSON/credentials without shell interpolation.
# -TimeoutSec is the connection limit; -CommandTimeoutSec bounds the whole invocation.
param(
    [Parameter(Mandatory = $true)][string]$Router,
    [string]$User = $env:MIKROTIK_USER,
    [string]$Pass = $env:MIKROTIK_PASS,
    [Parameter(Mandatory = $true)][string]$Cmd,
    [string]$Key = $env:MIKROTIK_KEY,
    [ValidateRange(1, 65535)][int]$Port = 22,
    [ValidateRange(1, 120)][int]$TimeoutSec = 10,
    [ValidateRange(1, 600)][int]$CommandTimeoutSec = 60,
    [string]$KnownHostsFile,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
try {
    $taskConfig = @{
        router = $Router; user = $User; password = $Pass; command = $Cmd;
        key = $Key; port = $Port; connectTimeout = $TimeoutSec;
        timeout = $CommandTimeoutSec; knownHosts = $KnownHostsFile;
        dryRun = [bool]$DryRun
    }
    # Explicit UTF-8 avoids corrupting non-ASCII comments in Windows PowerShell 5.1.
    $taskOldEncoding = $OutputEncoding
    try {
        $OutputEncoding = New-Object System.Text.UTF8Encoding
        ($taskConfig | ConvertTo-Json -Compress) | & node (Join-Path $PSScriptRoot 'ssh.js') --stdin
        $taskExitCode = $LASTEXITCODE
    } finally { $OutputEncoding = $taskOldEncoding }
    exit $taskExitCode
} catch {
    Write-Error $_
    exit 1
}
