"""
Report Generator
------------------
Turns the list of diagnostic check results into:
  1. A structured JSON file (machine readable - ticketing systems, dashboards)
  2. A human-readable Markdown report with an executive summary,
     root-cause notes, and recommended remediation steps.

This is the piece that turns "a bunch of scripts" into something a
help-desk technician can actually hand to a customer or attach to a
ticket.
"""
from __future__ import annotations

import json
import platform
import socket
from datetime import datetime, timezone

STATUS_ORDER = {"CRITICAL": 0, "ERROR": 1, "WARNING": 2, "OK": 3}
STATUS_ICON = {"OK": "✅", "WARNING": "⚠️", "CRITICAL": "🛑", "ERROR": "❓"}


def _overall_status(results: list[dict]) -> str:
    worst = min((STATUS_ORDER.get(r["status"], 3) for r in results), default=3)
    for name, rank in STATUS_ORDER.items():
        if rank == worst:
            return name
    return "OK"


def _machine_info() -> dict:
    return {
        "hostname": socket.gethostname(),
        "os": platform.platform(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def build_report(results: list[dict], remediation_results: list[dict] | None = None) -> dict:
    """Assemble the full structured report dict from raw check/remediation results."""
    remediation_results = remediation_results or []
    overall = _overall_status(results)

    counts = {"OK": 0, "WARNING": 0, "CRITICAL": 0, "ERROR": 0}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1

    return {
        "machine_info": _machine_info(),
        "overall_status": overall,
        "status_counts": counts,
        "checks": results,
        "remediation": remediation_results,
    }


def write_json(report: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)


def write_markdown(report: dict, path: str) -> None:
    info = report["machine_info"]
    overall = report["overall_status"]
    counts = report["status_counts"]

    lines = []
    lines.append("# IT Diagnostic Report")
    lines.append("")
    lines.append(f"**Host:** `{info['hostname']}`  ")
    lines.append(f"**OS:** {info['os']}  ")
    lines.append(f"**Generated:** {info['generated_at']}  ")
    lines.append(f"**Overall Status:** {STATUS_ICON.get(overall, '')} **{overall}**")
    lines.append("")
    lines.append(
        f"| OK | Warning | Critical | Error |\n|----|---------|----------|-------|\n"
        f"| {counts.get('OK', 0)} | {counts.get('WARNING', 0)} | {counts.get('CRITICAL', 0)} | {counts.get('ERROR', 0)} |"
    )
    lines.append("")
    lines.append("## Diagnostic Results")
    lines.append("")

    for check in report["checks"]:
        icon = STATUS_ICON.get(check["status"], "")
        title = check["check"].replace("_", " ").title()
        lines.append(f"### {icon} {title} — {check['status']}")
        lines.append("")
        lines.append(check["summary"])
        if check.get("recommendation"):
            lines.append("")
            lines.append(f"**Recommended action:** {check['recommendation']}")
        lines.append("")

    if report.get("remediation"):
        lines.append("## Remediation Actions")
        lines.append("")
        for fix in report["remediation"]:
            status_word = "APPLIED" if fix.get("applied") else "DRY RUN"
            lines.append(f"### {fix['fix'].replace('_', ' ').title()} — {status_word}")
            lines.append("")
            lines.append(fix["summary"])
            lines.append("")

    lines.append("---")
    lines.append("_Generated automatically by the Automated IT Troubleshooting Toolkit._")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
