<# Run after committing and pushing main. No implicit commit or push. #>
[CmdletBinding()]
param(
    [ValidateSet('check','deploy','status')]
    [string]$Action = 'check',
    [string]$Target,
    [hashtable]$Option = @{}
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
function Invoke-Git {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$GitArguments)
    $result = & git -C $PSScriptRoot @GitArguments
    if ($LASTEXITCODE -ne 0) { throw "Git failed: $GitArguments" }
    return $result
}
$expected = ''
if ($Action -ne 'status') {
    if ((Invoke-Git @('branch','--show-current')) -ne 'main') { throw 'Switch to main before deploying.' }
    if (Invoke-Git @('status','--porcelain','--untracked-files=all')) { throw 'Commit your changes before deploying.' }
    Invoke-Git @('fetch','--prune','origin')
    $expected = Invoke-Git @('rev-parse','HEAD')
    if ($expected -ne (Invoke-Git @('rev-parse','origin/main'))) { throw 'Local main differs from origin/main. Push or pull --ff-only first.' }
}
# Arguments are restricted to enums and a Git-generated hexadecimal SHA.
$remote = "bash /home/vhbchieu/home-server/minecraft-server/scripts/update.sh $Action $expected"
$connection = @{Command=$remote; Option=$Option}
if ($PSBoundParameters.ContainsKey('Target')) { $connection.Target = $Target }
& (Join-Path $PSScriptRoot 'ssh.ps1') @connection
if ($LASTEXITCODE -ne 0) { throw "Deployment command failed with exit code $LASTEXITCODE" }
