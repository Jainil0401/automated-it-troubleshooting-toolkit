<#
.SYNOPSIS
    Collects a full system health snapshot: CPU, memory, disk, and OS uptime.

.DESCRIPTION
    Standalone PowerShell version of the toolkit's cpu_memory + disk_health
    Python checks - useful for technicians who want a quick read without
    invoking Python, or for scheduled tasks / Group Policy startup scripts.

.PARAMETER OutputPath
    Optional path to write the results as JSON. If omitted, prints to console.

.EXAMPLE
    .\Get-SystemHealth.ps1
    .\Get-SystemHealth.ps1 -OutputPath C:\Reports\health.json
#>

[CmdletBinding()]
param(
    [string]$OutputPath
)

function Get-CpuMemorySnapshot {
    $cpu = (Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
    $os = Get-CimInstance Win32_OperatingSystem
    $totalMemMB = [math]::Round($os.TotalVisibleMemorySize / 1024, 1)
    $freeMemMB = [math]::Round($os.FreePhysicalMemory / 1024, 1)
    $usedMemPct = [math]::Round((($os.TotalVisibleMemorySize - $os.FreePhysicalMemory) / $os.TotalVisibleMemorySize) * 100, 1)
    $uptime = (Get-Date) - $os.LastBootUpTime

    [PSCustomObject]@{
        CpuLoadPercent   = $cpu
        MemoryUsedPercent = $usedMemPct
        TotalMemoryMB    = $totalMemMB
        FreeMemoryMB     = $freeMemMB
        UptimeDays       = [math]::Round($uptime.TotalDays, 2)
        LastBootTime     = $os.LastBootUpTime
    }
}

function Get-DiskSnapshot {
    Get-Volume | Where-Object { $_.DriveLetter } | ForEach-Object {
        $freePct = if ($_.Size -gt 0) { [math]::Round(($_.SizeRemaining / $_.Size) * 100, 1) } else { 0 }
        [PSCustomObject]@{
            Drive        = "$($_.DriveLetter):"
            FreeGB       = [math]::Round($_.SizeRemaining / 1GB, 2)
            SizeGB       = [math]::Round($_.Size / 1GB, 2)
            FreePercent  = $freePct
            HealthStatus = $_.HealthStatus
        }
    }
}

Write-Host "Collecting system health snapshot..." -ForegroundColor Cyan

$snapshot = [PSCustomObject]@{
    Timestamp = (Get-Date).ToString("o")
    Hostname  = $env:COMPUTERNAME
    System    = Get-CpuMemorySnapshot
    Disks     = @(Get-DiskSnapshot)
}

if ($OutputPath) {
    $snapshot | ConvertTo-Json -Depth 4 | Out-File -FilePath $OutputPath -Encoding utf8
    Write-Host "Report written to $OutputPath" -ForegroundColor Green
} else {
    $snapshot.System | Format-List
    $snapshot.Disks | Format-Table -AutoSize
}

# Flag anything that would warrant a support ticket
if ($snapshot.System.CpuLoadPercent -ge 90) {
    Write-Warning "CPU load is critically high ($($snapshot.System.CpuLoadPercent)%)."
}
if ($snapshot.System.MemoryUsedPercent -ge 90) {
    Write-Warning "Memory usage is critically high ($($snapshot.System.MemoryUsedPercent)%)."
}
foreach ($disk in $snapshot.Disks) {
    if ($disk.FreePercent -le 10) {
        Write-Warning "Drive $($disk.Drive) is critically low on space ($($disk.FreePercent)% free)."
    }
}
