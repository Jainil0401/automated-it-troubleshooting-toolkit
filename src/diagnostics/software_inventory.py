"""
Installed Software Inventory
-----------------------------
Pulls the installed-application list from the registry (via PowerShell)
so support staff have an up to date software manifest without remoting
into the machine - useful for license audits and troubleshooting
"which version is installed" tickets.
"""
from __future__ import annotations

from ._shell import is_windows, run_powershell

# A small watch-list of applications that commonly cause support tickets
# when missing or badly out of date. Extend this list for your environment.
WATCHLIST = ["Google Chrome", "Microsoft Edge", "Zoom", "Adobe Acrobat"]


def _collect_windows() -> dict:
    script = (
        "$paths = 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*',"
        "'HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*'; "
        "Get-ItemProperty $paths -ErrorAction SilentlyContinue | "
        "Where-Object { $_.DisplayName } | "
        "Select-Object DisplayName, DisplayVersion | "
        "ForEach-Object { \"$($_.DisplayName)|$($_.DisplayVersion)\" }"
    )
    result = run_powershell(script, timeout=30)
    apps = []
    if result.ok and result.stdout:
        for line in result.stdout.splitlines():
            parts = line.split("|")
            name = parts[0].strip() if parts else ""
            version = parts[1].strip() if len(parts) > 1 else ""
            if name:
                apps.append({"name": name, "version": version or "unknown"})
    return {"available": bool(apps), "apps": apps, "error": result.error}


def _collect_fallback() -> dict:
    return {
        "available": False,
        "apps": [],
        "error": "Registry-based inventory is Windows-specific. Use dpkg/brew equivalents elsewhere.",
    }


def run() -> dict:
    data = _collect_windows() if is_windows() else _collect_fallback()

    if not data.get("available"):
        return {
            "check": "software_inventory",
            "status": "ERROR",
            "summary": data.get("error", "Could not enumerate installed software."),
            "details": data,
            "recommendation": None,
        }

    installed_names = {app["name"].lower() for app in data["apps"]}
    missing = [w for w in WATCHLIST if not any(w.lower() in name for name in installed_names)]

    status = "WARNING" if missing else "OK"
    summary = (
        f"{len(data['apps'])} applications found. Missing from watch-list: {', '.join(missing)}."
        if missing
        else f"{len(data['apps'])} applications found. All watch-list software present."
    )

    return {
        "check": "software_inventory",
        "status": status,
        "summary": summary,
        "details": {"total_installed": len(data["apps"]), "apps": data["apps"], "missing_watchlist": missing},
        "recommendation": "Install or provision missing standard software via your deployment tool." if missing else None,
    }
