<#
.SYNOPSIS
    Applies the standard first-line fixes for "no internet access" tickets.

.DESCRIPTION
    Flushes the DNS cache, releases/renews the DHCP lease, and resets the
    Winsock catalog. Requires an elevated (Administrator) PowerShell
    session. Mirrors the toolkit's remediation/network_fix.py module.

.PARAMETER WhatIf
    Preview the actions without executing them.

.EXAMPLE
    .\Repair-NetworkConnection.ps1
    .\Repair-NetworkConnection.ps1 -WhatIf
#>

[CmdletBinding(SupportsShouldProcess = $true)]
param()

function Test-IsAdmin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not (Test-IsAdmin)) {
    Write-Error "This script must be run from an elevated (Administrator) PowerShell session."
    exit 1
}

$steps = @(
    @{ Label = "Flush DNS resolver cache"; Action = { ipconfig /flushdns } },
    @{ Label = "Release DHCP lease";        Action = { ipconfig /release } },
    @{ Label = "Renew DHCP lease";          Action = { ipconfig /renew } },
    @{ Label = "Reset Winsock catalog";     Action = { netsh winsock reset } }
)

foreach ($step in $steps) {
    if ($PSCmdlet.ShouldProcess($step.Label)) {
        Write-Host "[*] $($step.Label)..." -ForegroundColor Cyan
        try {
            & $step.Action | Out-Null
            Write-Host "    Done." -ForegroundColor Green
        } catch {
            Write-Warning "    Failed: $($_.Exception.Message)"
        }
    }
}

Write-Host "`nA restart is recommended for the Winsock reset to take full effect." -ForegroundColor Yellow
