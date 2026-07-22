"""
Disk Health Check
-----------------
Reports free space per volume (Windows) or per mount point (fallback),
plus S.M.A.R.T.-style status when available via `Get-PhysicalDisk`.
"""
from __future__ import annotations

import shutil

from ._shell import is_windows, run_powershell

FREE_SPACE_WARNING_PCT = 15.0
FREE_SPACE_CRITICAL_PCT = 5.0


def _collect_windows() -> dict:
    volumes_script = (
        "Get-Volume | Where-Object { $_.DriveLetter } | ForEach-Object { "
        "\"$($_.DriveLetter)|$($_.SizeRemaining)|$($_.Size)|$($_.HealthStatus)\" }"
    )
    result = run_powershell(volumes_script)
    volumes = []
    if result.ok and result.stdout:
        for line in result.stdout.splitlines():
            parts = line.split("|")
            if len(parts) != 4:
                continue
            letter, remaining, size, health = parts
            try:
                remaining_gb = round(float(remaining) / (1024**3), 2)
                size_gb = round(float(size) / (1024**3), 2)
                free_pct = round((float(remaining) / float(size)) * 100, 1) if float(size) else 0.0
            except ValueError:
                continue
            volumes.append(
                {
                    "drive": f"{letter}:",
                    "free_gb": remaining_gb,
                    "size_gb": size_gb,
                    "free_percent": free_pct,
                    "health_status": health,
                }
            )

    physical_disk_script = (
        "Get-PhysicalDisk | ForEach-Object { \"$($_.DeviceId)|$($_.HealthStatus)|$($_.OperationalStatus)\" }"
    )
    pd_result = run_powershell(physical_disk_script)
    physical_disks = []
    if pd_result.ok and pd_result.stdout:
        for line in pd_result.stdout.splitlines():
            parts = line.split("|")
            if len(parts) == 3:
                physical_disks.append(
                    {"device_id": parts[0], "health_status": parts[1], "operational_status": parts[2]}
                )

    return {"available": bool(volumes), "volumes": volumes, "physical_disks": physical_disks}


def _collect_fallback() -> dict:
    volumes = []
    for mount in ("/", "/home"):
        try:
            usage = shutil.disk_usage(mount)
            free_pct = round((usage.free / usage.total) * 100, 1) if usage.total else 0.0
            volumes.append(
                {
                    "drive": mount,
                    "free_gb": round(usage.free / (1024**3), 2),
                    "size_gb": round(usage.total / (1024**3), 2),
                    "free_percent": free_pct,
                    "health_status": "Unknown",
                }
            )
        except FileNotFoundError:
            continue
    return {"available": bool(volumes), "volumes": volumes, "physical_disks": []}


def run() -> dict:
    data = _collect_windows() if is_windows() else _collect_fallback()

    if not data.get("available"):
        return {
            "check": "disk_health",
            "status": "ERROR",
            "summary": "Could not read volume information.",
            "details": data,
            "recommendation": "Verify the account running the toolkit has permission to query disk volumes.",
        }

    status = "OK"
    notes = []
    low_space_drives = []

    for vol in data["volumes"]:
        pct = vol["free_percent"]
        if pct <= FREE_SPACE_CRITICAL_PCT:
            status = "CRITICAL"
            low_space_drives.append(vol["drive"])
        elif pct <= FREE_SPACE_WARNING_PCT and status != "CRITICAL":
            status = "WARNING"
            low_space_drives.append(vol["drive"])

        if vol.get("health_status") not in ("Healthy", "Unknown"):
            status = "CRITICAL"
            notes.append(f"{vol['drive']} reports health status '{vol['health_status']}'.")

    for disk in data.get("physical_disks", []):
        if disk.get("health_status") not in ("Healthy",):
            status = "CRITICAL"
            notes.append(f"Physical disk {disk['device_id']} reports '{disk['health_status']}'.")

    if low_space_drives:
        notes.append(f"Low free space on: {', '.join(low_space_drives)}.")

    if not notes:
        notes.append("All volumes have sufficient free space and healthy status.")

    recommendation = None
    if low_space_drives:
        recommendation = (
            "Run Disk Cleanup, clear temp/cache directories, or use the toolkit's "
            "'disk_cleanup' remediation module to reclaim space."
        )
    if status == "CRITICAL" and any("health status" in n or "reports" in n for n in notes):
        recommendation = (recommendation + " " if recommendation else "") + (
            "Back up data immediately and run a full disk diagnostic (chkdsk / manufacturer tool) — "
            "degraded health status can precede drive failure."
        )

    return {
        "check": "disk_health",
        "status": status,
        "summary": " ".join(notes),
        "details": data,
        "recommendation": recommendation,
    }
