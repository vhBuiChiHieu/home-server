<#
.SYNOPSIS
Connect to the home server with shared SSH defaults.
.EXAMPLE
.\ssh.ps1 'whoami; hostname; uptime'
.EXAMPLE
.\ssh.ps1 'uptime' -Target 'vhbchieu@192.168.1.245' -Option @{ConnectTimeout=20}
#>
[CmdletBinding()]
param(
    [Parameter(Position=0)]
    [string]$Command,
    [ValidatePattern('^(?!-)[^\s]+$')]
    [string]$Target = 'vhbchieu@192.168.1.245',
    [hashtable]$Option = @{},
    [switch]$ShowConfig
)
$ErrorActionPreference = 'Stop'
# Return native SSH's exit code, including failed connections and remote commands.
$PSNativeCommandUseErrorActionPreference = $false
$options = [ordered]@{
    BatchMode = 'yes'
    ConnectTimeout = '10'
    StrictHostKeyChecking = 'yes'
    HostKeyAlias = '192.168.1.246'
}
foreach ($key in $Option.Keys) {
    if ($key -notmatch '^[A-Za-z][A-Za-z0-9]*$' -or
        $null -eq $Option[$key] -or [string]$Option[$key] -match '[\r\n]') {
        throw "Invalid SSH option: $key"
    }
    # Merge before building argv: OpenSSH uses the first value of most options.
    $options[$key] = [string]$Option[$key]
}
$sshArgs = @()
if ($ShowConfig) { $sshArgs += '-G' }
foreach ($key in $options.Keys) {
    $sshArgs += @('-o', "$key=$($options[$key])")
}
$sshArgs += $Target
if ($PSBoundParameters.ContainsKey('Command')) { $sshArgs += $Command }
& ssh @sshArgs
exit $LASTEXITCODE
