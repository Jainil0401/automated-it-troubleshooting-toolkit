<#
.SYNOPSIS
    Clears user/system temp files and the Recycle Bin to reclaim disk space.

.DESCRIPTION
    Non-destructive disk cleanup covering the same safe locations as the
    built-in Disk Cleanup wizard's "Temporary Files" and "Recycle Bin"
    categories. Reports how much space was freed. Mirrors the toolkit's
    remediation/disk_cleanup.py module.

.PARAMETER WhatIf
    Preview what would be deleted without deleting anything.

.EXAMPLE
    .\Clear-DiskSpace.ps1
    .\Clear-DiskSpace.ps1 -WhatIf
#>

[CmdletBinding(SupportsShouldProcess = $true)]
param()

function Get-FolderSizeMB {
    param([string]$Path)
    if (-not (Test-Path $Path)) { return 0 }
    $size = (Get-ChildItem -Path $Path -Recurse -Force -ErrorAction SilentlyContinue |
             Measure-Object -Property Length -Sum).Sum
    if (-not $size) { return 0 }
    return [math]::Round($size / 1MB, 1)
}

$targets = @(
    $env:TEMP,
    "$env:WINDIR\Temp"
)

$totalBefore = 0
foreach ($t in $targets) {
    $totalBefore += Get-FolderSizeMB -Path $t
}
Write-Host "Estimated reclaimable space in temp directories: $totalBefore MB" -ForegroundColor Cyan

foreach ($target in $targets) {
    if (-not (Test-Path $target)) { continue }
    if ($PSCmdlet.ShouldProcess($target, "Delete contents")) {
        Write-Host "[*] Clearing $target..." -ForegroundColor Cyan
        Get-ChildItem -Path $target -Recurse -Force -ErrorAction SilentlyContinue |
            Remove-Item -Force -Recurse -ErrorAction SilentlyContinue
    }
}

if ($PSCmdlet.ShouldProcess("Recycle Bin", "Empty")) {
    Write-Host "[*] Emptying Recycle Bin..." -ForegroundColor Cyan
    Clear-RecycleBin -Force -ErrorAction SilentlyContinue
}

$totalAfter = 0
foreach ($t in $targets) {
    $totalAfter += Get-FolderSizeMB -Path $t
}

Write-Host "`nReclaimed approximately $([math]::Round($totalBefore - $totalAfter, 1)) MB." -ForegroundColor Green
