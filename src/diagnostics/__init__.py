"""
Diagnostics package
--------------------
Each module in this package performs one focused system health check and
returns a plain dictionary of results so the report generator and the CLI
don't need to know anything about *how* a check was performed.

Every check follows the same contract:

    run() -> dict:
        {
            "check": "<name>",
            "status": "OK" | "WARNING" | "CRITICAL" | "ERROR",
            "summary": "<one line human readable summary>",
            "details": {...},          # raw data collected
            "recommendation": "<str or None>"
        }
"""
