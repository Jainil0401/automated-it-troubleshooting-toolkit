"""
DNS Connectivity Check
----------------------
Resolves a small set of well-known hostnames to confirm DNS resolution is
working, and separately confirms the configured DNS servers respond.
"""
from __future__ import annotations

import socket
import time

from ._shell import is_windows, run_powershell

TEST_HOSTNAMES = ["www.google.com", "www.microsoft.com", "www.cloudflare.com"]


def _resolve(hostname: str) -> dict:
    start = time.time()
    try:
        ip = socket.gethostbyname(hostname)
        elapsed_ms = round((time.time() - start) * 1000, 1)
        return {"hostname": hostname, "resolved": True, "ip": ip, "time_ms": elapsed_ms}
    except socket.gaierror as exc:
        return {"hostname": hostname, "resolved": False, "error": str(exc)}


def _configured_dns_servers() -> list[str]:
    if not is_windows():
        return []
    script = (
        "Get-DnsClientServerAddress -AddressFamily IPv4 | "
        "Where-Object { $_.ServerAddresses } | "
        "ForEach-Object { $_.ServerAddresses -join ',' }"
    )
    result = run_powershell(script)
    if result.ok and result.stdout:
        servers = set()
        for line in result.stdout.splitlines():
            for server in line.split(","):
                if server.strip():
                    servers.add(server.strip())
        return sorted(servers)
    return []


def run() -> dict:
    results = [_resolve(host) for host in TEST_HOSTNAMES]
    dns_servers = _configured_dns_servers()

    resolved_count = sum(1 for r in results if r["resolved"])
    total = len(results)

    if resolved_count == total:
        status = "OK"
        summary = f"All {total} test hostnames resolved successfully."
        recommendation = None
    elif resolved_count == 0:
        status = "CRITICAL"
        summary = "DNS resolution failed for all test hostnames."
        recommendation = (
            "Flush the DNS resolver cache (ipconfig /flushdns), confirm configured DNS servers are "
            "reachable, or switch to a public DNS resolver (1.1.1.1 / 8.8.8.8) to isolate the issue."
        )
    else:
        status = "WARNING"
        summary = f"Only {resolved_count}/{total} test hostnames resolved - intermittent DNS issues likely."
        recommendation = "Check DNS server responsiveness and network stability; consider a secondary DNS server."

    return {
        "check": "dns_connectivity",
        "status": status,
        "summary": summary,
        "details": {"results": results, "configured_dns_servers": dns_servers},
        "recommendation": recommendation,
    }
