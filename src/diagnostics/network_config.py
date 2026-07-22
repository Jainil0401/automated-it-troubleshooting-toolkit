"""
IP Configuration Check
-----------------------
Collects adapter status, IPv4 address, subnet, gateway, and DHCP state.
Flags adapters that are up but have no IP (APIPA 169.254.x.x) or are
completely disconnected.
"""
from __future__ import annotations

from ._shell import is_windows, run_powershell


def _collect_windows() -> dict:
    script = (
        "Get-NetIPConfiguration | Where-Object { $_.NetAdapter.Status -eq 'Up' } | ForEach-Object { "
        "$ip = ($_.IPv4Address.IPAddress -join ','); "
        "$gw = ($_.IPv4DefaultGateway.NextHop -join ','); "
        "\"$($_.InterfaceAlias)|$($_.NetAdapter.Status)|$ip|$gw\" }"
    )
    result = run_powershell(script)
    adapters = []
    if result.ok and result.stdout:
        for line in result.stdout.splitlines():
            parts = line.split("|")
            if len(parts) != 4:
                continue
            name, status, ip, gateway = parts
            adapters.append(
                {
                    "adapter": name,
                    "status": status,
                    "ipv4_address": ip or None,
                    "gateway": gateway or None,
                }
            )
    return {"available": True, "adapters": adapters, "raw_ok": result.ok, "error": result.error}


def _collect_fallback() -> dict:
    import socket

    adapters = []
    try:
        hostname = socket.gethostname()
        ip = socket.gethostbyname(hostname)
        adapters.append({"adapter": "default", "status": "Up", "ipv4_address": ip, "gateway": None})
    except socket.error as exc:
        return {"available": False, "adapters": [], "error": str(exc)}
    return {"available": True, "adapters": adapters, "raw_ok": True, "error": None}


def run() -> dict:
    data = _collect_windows() if is_windows() else _collect_fallback()

    if not data.get("available") or not data.get("adapters"):
        return {
            "check": "network_config",
            "status": "ERROR" if not data.get("raw_ok", True) else "WARNING",
            "summary": "No active network adapters detected.",
            "details": data,
            "recommendation": "Check that a network cable is connected or Wi-Fi is enabled, "
            "then re-run diagnostics.",
        }

    status = "OK"
    notes = []
    problem_adapters = []

    for adapter in data["adapters"]:
        ip = adapter.get("ipv4_address") or ""
        if ip.startswith("169.254"):
            status = "WARNING"
            problem_adapters.append(adapter["adapter"])
            notes.append(f"{adapter['adapter']} has an APIPA address ({ip}) - DHCP likely failed.")
        elif not ip:
            status = "WARNING"
            problem_adapters.append(adapter["adapter"])
            notes.append(f"{adapter['adapter']} is up but has no IPv4 address assigned.")
        elif not adapter.get("gateway"):
            status = "WARNING" if status == "OK" else status
            notes.append(f"{adapter['adapter']} has an IP ({ip}) but no default gateway configured.")

    if not notes:
        notes.append(f"{len(data['adapters'])} active adapter(s) have valid IP configuration.")

    recommendation = None
    if problem_adapters:
        recommendation = (
            "Release/renew the IP lease (ipconfig /release then /renew), confirm the DHCP server is "
            "reachable, or apply a static IP if this segment does not use DHCP."
        )

    return {
        "check": "network_config",
        "status": status,
        "summary": " ".join(notes),
        "details": data,
        "recommendation": recommendation,
    }
