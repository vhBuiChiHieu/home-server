param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('status','start','stop','restart','logs','backup','backups','console')]
    [string]$Action,
    [string]$Command,
    [string]$Target,
    [hashtable]$Option = @{}
)
$ErrorActionPreference = 'Stop'
switch ($Action) {
    'status' { $remote = 'systemctl status vhbchieu-minecraft.service --no-pager; systemctl list-timers vhbchieu-minecraft-backup.timer --no-pager' }
    'start' { $remote = 'sudo -n systemctl start vhbchieu-minecraft.service' }
    'stop' { $remote = 'sudo -n systemctl stop vhbchieu-minecraft.service' }
    'restart' { $remote = 'sudo -n systemctl restart vhbchieu-minecraft.service' }
    'logs' { $remote = 'sudo -n journalctl -u vhbchieu-minecraft.service -n 80 --no-pager' }
    'backup' { $remote = 'sudo -n systemctl start vhbchieu-minecraft-backup.service && sudo -n journalctl -u vhbchieu-minecraft-backup.service -n 25 --no-pager' }
    'backups' { $remote = 'systemctl list-timers vhbchieu-minecraft-backup.timer --no-pager; sudo -n ls -lh /mnt/data/minecraft-server/backups; sudo -n journalctl -u vhbchieu-minecraft-backup.service -n 15 --no-pager' }
    'console' {
        if ([string]::IsNullOrWhiteSpace($Command) -or $Command -match '[\r\n]') { throw 'Provide one console command.' }
        $encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Command))
        # Only base64 is interpolated, so shell metacharacters in commands never execute remotely.
        $remote = "printf %s '$encoded' | base64 -d | sudo -n -u vhbmc python3 /srv/minecraft-server/scripts/console-stdin.py"
    }
}
$connection = @{Command=$remote; Option=$Option}
if ($PSBoundParameters.ContainsKey('Target')) { $connection.Target = $Target }
& (Join-Path $PSScriptRoot 'ssh.ps1') @connection
if ($LASTEXITCODE -ne 0) { throw "Remote action failed with exit code $LASTEXITCODE" }
