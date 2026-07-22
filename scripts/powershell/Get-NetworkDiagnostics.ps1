<#
.SYNOPSIS
    Runs a full network diagnostic pass: adapter status, IP config, DNS
    resolution, and gateway/internet reachability.

.DESCRIPTION
    Standalone PowerShell version of the toolkit's network_config,
    dns_check, and latency_check Python modules. Designed to be run
    directly by a technician or scheduled as a recurring health check.

.EXAMPLE
    .\Get-NetworkDiagnostics.ps1
#>

[CmdletBinding()]
param()

Write-Host "=== Network Adapter Configuration ===" -ForegroundColor Cyan
$adapters = Get-NetIPConfiguration | Where-Object { $_.NetAdapter.Status -eq 'Up' }

if (-not $adapters) {
    Write-Warning "No active network adapters found."
} else {
    foreach ($adapter in $adapters) {
        $ip = $adapter.IPv4Address.IPAddress -join ', '
        $gateway = $adapter.IPv4DefaultGateway.NextHop -join ', '

        [PSCustomObject]@{
            Adapter = $adapter.InterfaceAlias
            Status  = $adapter.NetAdapter.Status
            IPv4    = $ip
            Gateway = $gateway
        } | Format-List

        if ($ip -like "169.254*") {
            Write-Warning "$($adapter.InterfaceAlias) has an APIPA address - DHCP likely failed."
        }
        if (-not $gateway) {
            Write-Warning "$($adapter.InterfaceAlias) has no default gateway configured."
        }
    }
}

Write-Host "`n=== DNS Resolution Test ===" -ForegroundColor Cyan
$testHosts = @("www.google.com", "www.microsoft.com", "www.cloudflare.com")
$resolved = 0
foreach ($h in $testHosts) {
    try {
        $result = Resolve-DnsName -Name $h -ErrorAction Stop | Select-Object -First 1
        Write-Host "  [OK] $h -> $($result.IPAddress)" -ForegroundColor Green
        $resolved++
    } catch {
        Write-Host "  [FAIL] $h did not resolve" -ForegroundColor Red
    }
}
if ($resolved -eq 0) {
    Write-Warning "DNS resolution failed for all test hostnames - flush DNS cache and check DNS server config."
}

Write-Host "`n=== Reachability Test ===" -ForegroundColor Cyan
$gatewayIp = (Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | Select-Object -First 1).IPv4DefaultGateway.NextHop

if ($gatewayIp) {
    $gwPing = Test-Connection -ComputerName $gatewayIp -Count 4 -Quiet
    Write-Host "  Gateway ($gatewayIp): $(if ($gwPing) { 'Reachable' } else { 'UNREACHABLE' })" -ForegroundColor $(if ($gwPing) { 'Green' } else { 'Red' })
} else {
    Write-Warning "No default gateway detected - cannot test local reachability."
}

$internetPing = Test-Connection -ComputerName "8.8.8.8" -Count 4 -Quiet
Write-Host "  Internet (8.8.8.8): $(if ($internetPing) { 'Reachable' } else { 'UNREACHABLE' })" -ForegroundColor $(if ($internetPing) { 'Green' } else { 'Red' })

if ($gatewayIp -and -not $gwPing) {
    Write-Warning "Local network appears down - check cabling / Wi-Fi / router."
} elseif (-not $internetPing) {
    Write-Warning "Local network is fine but internet is unreachable - likely an ISP/modem issue."
}
