[CmdletBinding()]
param(
    [string]$LabPath = (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)),
    [int]$RequiredFreeGiB = 30
)

# Read-only. Print a sanitized snapshot; no installs, deletion or system changes.
$ErrorActionPreference = 'Stop'
$readErrors = [System.Collections.Generic.List[string]]::new()
$cpu = $null
$machine = $null
$os = $null
try { $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 }
catch { $readErrors.Add('CPU CIM query unavailable; use an unrestricted read-only session.') }
try { $machine = Get-CimInstance Win32_ComputerSystem }
catch { $readErrors.Add('Physical RAM/hypervisor CIM query unavailable.') }
try { $os = Get-CimInstance Win32_OperatingSystem }
catch { $readErrors.Add('OS/free memory CIM query unavailable.') }

$labAbsolute = [System.IO.Path]::GetFullPath($LabPath)
$volumeRoot = [System.IO.Path]::GetPathRoot($labAbsolute)
$selectedDrive = [System.IO.DriveInfo]::new($volumeRoot)
$volumes = @([System.IO.DriveInfo]::GetDrives() |
    Where-Object { $_.IsReady -and $_.DriveType -eq 'Fixed' } |
    ForEach-Object { [ordered]@{
        volume = $_.Name
        total_bytes = $_.TotalSize
        free_bytes = $_.AvailableFreeSpace
        free_gib = [math]::Round($_.AvailableFreeSpace / 1GB, 2)
    } })

$components = @(
    @{ name = 'gns3_gui'; path = 'C:\Program Files\GNS3\gns3.exe' },
    @{ name = 'gns3_server'; path = 'C:\Program Files\GNS3\gns3server.exe' },
    @{ name = 'vmware_vmrun'; path = 'C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe' },
    @{ name = 'tailscale_windows'; path = 'C:\Program Files\Tailscale\tailscale.exe' },
    @{ name = 'virtualbox'; path = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe' }
)
$componentRows = @(foreach ($component in $components) {
    $exists = Test-Path -LiteralPath $component.path -PathType Leaf
    $version = $null
    if ($exists) { $version = (Get-Item -LiteralPath $component.path).VersionInfo.ProductVersion }
    [ordered]@{ name = $component.name; path = $component.path; found = $exists; version = $version }
})

$installRows = @(Get-ItemProperty 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
    Where-Object { $_.DisplayName -match 'GNS3|VMware|Tailscale|VirtualBox' } |
    Select-Object DisplayName, DisplayVersion, InstallLocation)

$vmNames = @()
$virtualBox = $components | Where-Object { $_.name -eq 'virtualbox' }
if (Test-Path -LiteralPath $virtualBox.path -PathType Leaf) {
    try {
        $vmOutput = @(& $virtualBox.path list vms 2>$null)
        if ($LASTEXITCODE -eq 0) {
            $vmNames = @($vmOutput | ForEach-Object {
                if ($_ -match '^"(.*)"\s+\{') { $Matches[1] }
            })
        } else { $readErrors.Add('VirtualBox VM list unavailable.') }
    } catch { $readErrors.Add('VirtualBox VM list unavailable.') }
}

$processRows = @(Get-Process -ErrorAction SilentlyContinue |
    Where-Object { $_.ProcessName -match 'gns3|vmware|vmx|vbox|qemu|tailscale' } |
    ForEach-Object { [ordered]@{
        name = $_.ProcessName; working_set_bytes = $_.WorkingSet64
    } })
$now = [DateTimeOffset]::UtcNow
$vietnamZone = [TimeZoneInfo]::FindSystemTimeZoneById('SE Asia Standard Time')
$freeRam = $null
if ($null -ne $os) { $freeRam = [math]::Round(($os.FreePhysicalMemory * 1KB) / 1GB, 2) }
$totalRam = $null
if ($null -ne $machine) { $totalRam = [math]::Round($machine.TotalPhysicalMemory / 1GB, 2) }
$gate = 'BLOCKED'
if ($selectedDrive.AvailableFreeSpace -ge ($RequiredFreeGiB * 1GB)) { $gate = 'PASS' }

[ordered]@{
    observed_at_utc = $now.ToString('o')
    observed_at_vietnam = [TimeZoneInfo]::ConvertTime($now, $vietnamZone).ToString('o')
    host = [ordered]@{
        cpu = $(if ($cpu) { $cpu.Name } else { $env:PROCESSOR_IDENTIFIER })
        cores = $(if ($cpu) { $cpu.NumberOfCores } else { $null })
        logical_processors = [Environment]::ProcessorCount
        total_ram_gib = $totalRam
        free_ram_gib = $freeRam
        os = $(if ($os) { $os.Caption } else { [Environment]::OSVersion.VersionString })
        hypervisor_present = $(if ($machine) { $machine.HypervisorPresent } else { $null })
        firmware_virtualization_reported = $(if ($cpu) { $cpu.VirtualizationFirmwareEnabled } else { $null })
        nested_acceleration_boot_test = 'NOT_PERFORMED_BY_PREFLIGHT; see separate canary evidence'
    }
    storage = [ordered]@{
        lab_path = $labAbsolute
        selected_volume = $volumeRoot
        required_free_gib = $RequiredFreeGiB
        free_bytes = $selectedDrive.AvailableFreeSpace
        free_gib = [math]::Round($selectedDrive.AvailableFreeSpace / 1GB, 2)
        gate = $gate
        volumes = $volumes
    }
    components = $componentRows
    registered_installations = $installRows
    existing_virtual_machines = $vmNames
    running_lab_processes = $processRows
    read_errors = @($readErrors)
} | ConvertTo-Json -Depth 6
