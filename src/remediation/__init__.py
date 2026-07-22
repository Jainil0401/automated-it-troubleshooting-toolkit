"""
Remediation package
--------------------
Each module implements one automated fix for a common IT issue flagged
by the diagnostics package. Every fix follows a "dry run by default"
contract - nothing destructive happens unless `apply=True` is passed
explicitly, so the toolkit is safe to run in report-only mode.

    run(apply: bool = False) -> dict:
        {
            "fix": "<name>",
            "applied": bool,
            "actions_taken": [...],
            "summary": "<str>"
        }
"""
