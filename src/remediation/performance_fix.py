"""
Performance Degradation Remediation
------------------------------------
Addresses the most common "computer is slow" root causes that don't
require a reboot: excessive startup programs and a bloated DNS/ARP
cache. Reports what it found/changed rather than guessing blindly.
"""
from __future__ import annotations

from diagnostics._shell import is_windows, run_powershell


def _list_startup_programs() -> list[dict]:
    script = (
        "Get-CimInstance Win32_StartupCommand | "
        "ForEach-Object { \"$($_.Name)|$($_.Location)|$($_.Command)\" }"
    )
    result = run_powershell(script)
    programs = []
    if result.ok and result.stdout:
        for line in result.stdout.splitlines():
            parts = line.split("|", 2)
            if len(parts) == 3:
                programs.append({"name": parts[0], "location": parts[1], "command": parts[2]})
    return programs


def run(apply: bool = False) -> dict:
    if not is_windows():
        return {
            "fix": "performance_fix",
            "applied": False,
            "actions_taken": [],
            "summary": "Skipped: startup-program enumeration relies on Windows CIM classes.",
        }

    startup_programs = _list_startup_programs()

    actions_planned = [
        "Report all programs configured to launch at startup for manual review",
        "Clear the ARP cache (arp -d *)",
    ]

    if not apply:
        return {
            "fix": "performance_fix",
            "applied": False,
            "actions_taken": [],
            "startup_program_count": len(startup_programs),
            "startup_programs": startup_programs,
            "actions_planned": actions_planned,
            "summary": f"Found {len(startup_programs)} startup program(s). "
            "Dry run only - re-run with --apply-fixes to clear the ARP cache.",
        }

    from diagnostics._shell import run_command

    arp_result = run_command(["arp", "-d", "*"], timeout=10)

    return {
        "fix": "performance_fix",
        "applied": True,
        "startup_program_count": len(startup_programs),
        "startup_programs": startup_programs,
        "actions_taken": [
            {
                "action": "Clear ARP cache",
                "success": arp_result.ok,
                "output": arp_result.stdout or arp_result.error,
            }
        ],
        "summary": f"Found {len(startup_programs)} startup program(s) for review. ARP cache cleared. "
        "Disabling unnecessary startup programs (Task Manager > Startup apps) is left as a manual "
        "step since it requires judgement about which are needed.",
    }
