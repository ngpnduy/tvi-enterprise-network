[CmdletBinding()]
param(
    [switch]$CanaryAssessment
)

# Stage only the pinned official installer/VM. This does not install or reboot.
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Split-Path -Parent (Split-Path -Parent $PSScriptRoot)))
$stageRoot = [IO.Path]::GetFullPath((Join-Path $repoRoot 'lab\installers'))
$manifestPath = Join-Path $repoRoot 'lab\host-downloads.json'
$drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($stageRoot))
$requiredFreeGiB = 30
if ($CanaryAssessment) {
    # Assessment downloads only: reserve 8 GiB plus a 2 GiB download allowance.
    # This does not relax the full-lab gate or authorize VM import/installation.
    $requiredFreeGiB = 10
}
if ($drive.AvailableFreeSpace -lt ($requiredFreeGiB * 1GB)) {
    [ordered]@{
        state = 'BLOCKED_STORAGE'
        volume = $drive.Name
        free_gib = [math]::Round($drive.AvailableFreeSpace / 1GB, 2)
        required_free_gib = $requiredFreeGiB
        files_downloaded = 0
    } | ConvertTo-Json
    exit 2
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
if ($manifest.gns3_version -ne '2.2.61') { throw 'Unexpected manifest version.' }
$expectedFiles = @('GNS3-2.2.61-all-in-one.exe', 'GNS3.VM.VMware.Workstation.2.2.61.zip')
$artifacts = @($manifest.artifacts)
if ($artifacts.Count -ne 2) { throw 'Expected exactly the two approved GNS3 artifacts.' }
foreach ($artifact in $artifacts) {
    if ($artifact.file -notin $expectedFiles -or $artifact.sha256 -notmatch '^[0-9a-f]{64}$') {
        throw 'Unexpected file or checksum in download manifest.'
    }
    $expectedUrl = 'https://github.com/GNS3/gns3-gui/releases/download/v2.2.61/' + $artifact.file
    if ($artifact.url -cne $expectedUrl) { throw 'Artifact URL differs from the pinned official release.' }
}

New-Item -ItemType Directory -Path $stageRoot -Force | Out-Null
$records = @()
foreach ($artifact in $artifacts) {
    $target = [IO.Path]::GetFullPath((Join-Path $stageRoot $artifact.file))
    if (-not $target.StartsWith($stageRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Download target escapes the staging directory.'
    }
    if (Test-Path -LiteralPath $target -PathType Leaf) {
        if ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -ne $artifact.sha256) {
            throw "Existing artifact has an unexpected checksum; preserved for inspection: $target"
        }
        $state = 'VERIFIED_EXISTING'
    } else {
        $partial = $target + '.partial'
        Invoke-WebRequest -Uri $artifact.url -OutFile $partial -UseBasicParsing -TimeoutSec 600
        $actualHash = (Get-FileHash -LiteralPath $partial -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actualHash -ne $artifact.sha256) {
            throw "Checksum mismatch; partial artifact preserved for inspection: $partial"
        }
        Move-Item -LiteralPath $partial -Destination $target
        $state = 'DOWNLOADED_AND_VERIFIED'
    }
    $records += [ordered]@{
        file = $artifact.file; state = $state
        sha256 = $artifact.sha256; bytes = (Get-Item -LiteralPath $target).Length
    }
}
[ordered]@{state='STAGED_NOT_INSTALLED';canary_assessment=[bool]$CanaryAssessment;directory=$stageRoot;artifacts=$records} | ConvertTo-Json -Depth 4
