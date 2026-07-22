"""
Network Remediation
--------------------
Automates the standard first-line fixes for connectivity and DNS
tickets: flush DNS cache, release/renew DHCP lease, reset Winsock.

These are the same steps a help-desk technician runs manually for the
majority of "no internet access" tickets - scripting them cuts average
handling time and removes room for user error.
"""
from __future__ import annotations

from diagnostics._shell import is_windows, run_command


def run(apply: bool = False) -> dict:
    actions_planned = [
        "Flush DNS resolver cache (ipconfig /flushdns)",
        "Release current DHCP lease (ipconfig /release)",
        "Renew DHCP lease (ipconfig /renew)",
        "Reset Winsock catalog (netsh winsock reset)",
    ]

    if not is_windows():
        return {
            "fix": "network_fix",
            "applied": False,
            "actions_taken": [],
            "actions_planned": actions_planned,
            "summary": "Skipped: these fixes use Windows-only networking commands (ipconfig, netsh).",
        }

    if not apply:
        return {
            "fix": "network_fix",
            "applied": False,
            "actions_taken": [],
            "actions_planned": actions_planned,
            "summary": "Dry run only - re-run with --apply-fixes to execute these commands.",
        }

    actions_taken = []
    for label, args in [
        ("Flush DNS cache", ["ipconfig", "/flushdns"]),
        ("Release DHCP lease", ["ipconfig", "/release"]),
        ("Renew DHCP lease", ["ipconfig", "/renew"]),
        ("Reset Winsock catalog", ["netsh", "winsock", "reset"]),
    ]:
        result = run_command(args, timeout=30)
        actions_taken.append({"action": label, "success": result.ok, "output": result.stdout or result.error})

    all_ok = all(a["success"] for a in actions_taken)
    return {
        "fix": "network_fix",
        "applied": True,
        "actions_taken": actions_taken,
        "actions_planned": actions_planned,
        "summary": "All network reset actions completed successfully."
        if all_ok
        else "Some network reset actions failed - review actions_taken for details. "
        "A reboot may be required for netsh winsock reset to take effect.",
    }
