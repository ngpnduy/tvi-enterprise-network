param()
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$stateDir = Join-Path $repoRoot 'lab\runtime\wsl-host'
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
$statePath = Join-Path $stateDir 'keepalive.json'
if (Test-Path -LiteralPath $statePath) {
    $previous = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
    $existing = Get-Process -Id $previous.process_id -ErrorAction SilentlyContinue
    $recordedStart = ([datetimeoffset]$previous.started_at_utc).UtcDateTime
    $startDifference = if ($existing) { [math]::Abs(($existing.StartTime.ToUniversalTime() - $recordedStart).TotalSeconds) } else { 999 }
    if ($existing -and $existing.ProcessName -eq 'wsl' -and $startDifference -lt 2) {
        Write-Output "GNS3 WSL keepalive already running (PID $($existing.Id))."
        exit 0
    }
}
# A live WSL client is required: systemd services alone do not keep WSL alive.
$gns3Address = if ($env:TVI_GNS3_HOST) { $env:TVI_GNS3_HOST } else { "127.0.0.1" }
$wslArguments = '--distribution Ubuntu --user root --exec /bin/sh -c "systemctl start tvi-gns3-access.service tvi-gns3.service; exec /bin/sleep infinity"'
$keepalive = Start-Process -FilePath "$env:WINDIR\System32\wsl.exe" -ArgumentList $wslArguments -WindowStyle Hidden -PassThru
@{process_id=$keepalive.Id; started_at_utc=$keepalive.StartTime.ToUniversalTime().ToString('o'); endpoint="http://${gns3Address}:80"; version='2.2.61'} | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding UTF8
Write-Output "GNS3 WSL keepalive started (PID $($keepalive.Id)); endpoint http://${gns3Address}:80."
