"""
CPU & Memory Utilization Check
------------------------------
Uses WMIC / CIM (via PowerShell) to pull live CPU load and memory
consumption on Windows. Falls back to `os` / `/proc` style stdlib
calculations on non-Windows systems so the module can still be unit
tested on any platform.
"""
from __future__ import annotations

import os

from ._shell import is_windows, run_powershell

CPU_WARNING_THRESHOLD = 80.0
CPU_CRITICAL_THRESHOLD = 95.0
MEM_WARNING_THRESHOLD = 80.0
MEM_CRITICAL_THRESHOLD = 90.0


def _collect_windows() -> dict:
    ps_script = (
        "$cpu = (Get-CimInstance Win32_Processor | "
        "Measure-Object -Property LoadPercentage -Average).Average; "
        "$os = Get-CimInstance Win32_OperatingSystem; "
        "$totalMem = $os.TotalVisibleMemorySize; "
        "$freeMem = $os.FreePhysicalMemory; "
        "$usedPct = [math]::Round((($totalMem - $freeMem) / $totalMem) * 100, 2); "
        "\"$cpu|$usedPct|$totalMem|$freeMem\""
    )
    result = run_powershell(ps_script)
    if not result.ok or not result.stdout:
        return {"available": False, "error": result.error or result.stderr}

    try:
        cpu_pct, mem_pct, total_kb, free_kb = result.stdout.split("|")
        return {
            "available": True,
            "cpu_percent": float(cpu_pct),
            "memory_percent": float(mem_pct),
            "total_memory_mb": round(float(total_kb) / 1024, 1),
            "free_memory_mb": round(float(free_kb) / 1024, 1),
        }
    except (ValueError, IndexError):
        return {"available": False, "error": f"Unexpected output: {result.stdout}"}


def _collect_fallback() -> dict:
    """Best-effort CPU/memory read using only the standard library (Linux/macOS)."""
    cpu_percent = None
    mem_percent = None
    total_mb = free_mb = None

    try:
        load1, _, _ = os.getloadavg()
        cpu_count = os.cpu_count() or 1
        cpu_percent = round(min(load1 / cpu_count, 1.0) * 100, 1)
    except (OSError, AttributeError):
        pass

    try:
        with open("/proc/meminfo") as f:
            meminfo = {}
            for line in f:
                key, value = line.split(":")
                meminfo[key.strip()] = int(value.strip().split()[0])
        total_kb = meminfo.get("MemTotal", 0)
        available_kb = meminfo.get("MemAvailable", 0)
        if total_kb:
            used_kb = total_kb - available_kb
            mem_percent = round((used_kb / total_kb) * 100, 1)
            total_mb = round(total_kb / 1024, 1)
            free_mb = round(available_kb / 1024, 1)
    except (FileNotFoundError, ValueError, KeyError):
        pass

    return {
        "available": cpu_percent is not None or mem_percent is not None,
        "cpu_percent": cpu_percent,
        "memory_percent": mem_percent,
        "total_memory_mb": total_mb,
        "free_memory_mb": free_mb,
        "note": "Approximate values collected via stdlib fallback (non-Windows host).",
    }


def run() -> dict:
    data = _collect_windows() if is_windows() else _collect_fallback()

    if not data.get("available"):
        return {
            "check": "cpu_memory",
            "status": "ERROR",
            "summary": "Could not read CPU/memory utilization.",
            "details": data,
            "recommendation": "Confirm the toolkit is running with sufficient privileges and that "
            "Windows Management Instrumentation (WMI) is not blocked by policy.",
        }

    cpu = data.get("cpu_percent")
    mem = data.get("memory_percent")

    status = "OK"
    notes = []

    if cpu is not None:
        if cpu >= CPU_CRITICAL_THRESHOLD:
            status = "CRITICAL"
            notes.append(f"CPU load is critically high at {cpu}%.")
        elif cpu >= CPU_WARNING_THRESHOLD:
            status = "WARNING" if status == "OK" else status
            notes.append(f"CPU load is elevated at {cpu}%.")

    if mem is not None:
        if mem >= MEM_CRITICAL_THRESHOLD:
            status = "CRITICAL"
            notes.append(f"Memory usage is critically high at {mem}%.")
        elif mem >= MEM_WARNING_THRESHOLD:
            status = "WARNING" if status == "OK" else status
            notes.append(f"Memory usage is elevated at {mem}%.")

    if not notes:
        notes.append(f"CPU at {cpu}% and memory at {mem}% are within normal range.")

    recommendation = None
    if status == "CRITICAL":
        recommendation = (
            "Identify top resource-consuming processes (Task Manager / Get-Process | Sort CPU) "
            "and consider closing non-essential applications or restarting the machine."
        )
    elif status == "WARNING":
        recommendation = "Monitor trend over time; consider closing background applications if it persists."

    return {
        "check": "cpu_memory",
        "status": status,
        "summary": " ".join(notes),
        "details": data,
        "recommendation": recommendation,
    }
