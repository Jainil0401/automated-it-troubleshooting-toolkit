"""
Running Services Check
-----------------------
Confirms a configurable list of "should always be running" Windows
services (e.g. Windows Update, Print Spooler, DNS Client) are active,
since a surprising number of help-desk tickets trace back to a stopped
service rather than a hardware fault.
"""
from __future__ import annotations

from ._shell import is_windows, run_powershell

CRITICAL_SERVICES = [
    "Dnscache",       # DNS Client
    "Dhcp",           # DHCP Client
    "Spooler",        # Print Spooler
    "wuauserv",       # Windows Update
    "WinDefend",      # Windows Defender
    "BITS",           # Background Intelligent Transfer Service
]


def _collect_windows() -> dict:
    names = ",".join(f"'{s}'" for s in CRITICAL_SERVICES)
    script = (
        f"Get-Service -Name {names} -ErrorAction SilentlyContinue | "
        "ForEach-Object { \"$($_.Name)|$($_.Status)|$($_.StartType)\" }"
    )
    result = run_powershell(script)
    services = []
    if result.ok and result.stdout:
        for line in result.stdout.splitlines():
            parts = line.split("|")
            if len(parts) == 3:
                services.append({"name": parts[0], "status": parts[1], "start_type": parts[2]})
    return {"available": True, "services": services, "error": result.error}


def _collect_fallback() -> dict:
    return {
        "available": False,
        "services": [],
        "error": "Service enumeration in this form is Windows-specific (Get-Service). "
        "On Linux/macOS use systemctl/launchctl equivalents.",
    }


def run() -> dict:
    data = _collect_windows() if is_windows() else _collect_fallback()

    if not data.get("services") and not data.get("available"):
        return {
            "check": "running_services",
            "status": "ERROR",
            "summary": data.get("error", "Could not query services."),
            "details": data,
            "recommendation": None,
        }

    stopped = [s for s in data["services"] if s["status"] != "Running"]
    status = "WARNING" if stopped else "OK"
    if stopped:
        names = ", ".join(f"{s['name']} ({s['status']})" for s in stopped)
        summary = f"{len(stopped)} monitored service(s) are not running: {names}."
        recommendation = (
            "Start the affected service(s) (Start-Service <name>) and set StartType to Automatic "
            "if it should persist across reboots."
        )
    else:
        summary = f"All {len(data['services'])} monitored services are running normally."
        recommendation = None

    return {
        "check": "running_services",
        "status": status,
        "summary": summary,
        "details": data,
        "recommendation": recommendation,
    }
