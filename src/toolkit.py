#!/usr/bin/env python3
"""
Automated IT Troubleshooting Toolkit
======================================
A command-line diagnostic and remediation tool for Windows desktop
support: runs a battery of system health checks, generates a structured
report with root-cause analysis, and (optionally) applies safe automated
fixes for the most common help-desk tickets.

Usage
-----
    python toolkit.py                      # run all checks, report only
    python toolkit.py --checks cpu,disk    # run a subset of checks
    python toolkit.py --apply-fixes        # run checks AND apply fixes
    python toolkit.py --output-dir reports # choose where reports are written

Exit codes
----------
    0  all checks OK
    1  one or more WARNING results
    2  one or more CRITICAL or ERROR results
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from diagnostics import (  # noqa: E402
    cpu_memory,
    disk_health,
    dns_check,
    latency_check,
    network_config,
    services_check,
    software_inventory,
)
from remediation import disk_cleanup, network_fix, performance_fix  # noqa: E402
from reports import report_generator  # noqa: E402

CHECK_REGISTRY = {
    "cpu": cpu_memory,
    "disk": disk_health,
    "network": network_config,
    "dns": dns_check,
    "latency": latency_check,
    "services": services_check,
    "software": software_inventory,
}

REMEDIATION_TRIGGERS = {
    # check name -> (status that triggers it, remediation module)
    "network": ({"WARNING", "CRITICAL"}, network_fix),
    "dns": ({"WARNING", "CRITICAL"}, network_fix),
    "disk": ({"WARNING", "CRITICAL"}, disk_cleanup),
    "cpu": ({"WARNING", "CRITICAL"}, performance_fix),
}

STATUS_EXIT_CODE = {"OK": 0, "WARNING": 1, "ERROR": 2, "CRITICAL": 2}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run automated IT diagnostics and (optionally) apply fixes."
    )
    parser.add_argument(
        "--checks",
        type=str,
        default="all",
        help=f"Comma-separated list of checks to run: {', '.join(CHECK_REGISTRY)}. Default: all.",
    )
    parser.add_argument(
        "--apply-fixes",
        action="store_true",
        help="Apply automated remediation for any WARNING/CRITICAL result (default is dry-run/report only).",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="reports",
        help="Directory to write JSON + Markdown reports into. Default: ./reports",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress console output; only write report files.",
    )
    return parser.parse_args(argv)


def resolve_checks(selection: str) -> list[str]:
    if selection == "all":
        return list(CHECK_REGISTRY)
    requested = [c.strip() for c in selection.split(",") if c.strip()]
    unknown = [c for c in requested if c not in CHECK_REGISTRY]
    if unknown:
        raise SystemExit(f"Unknown check(s): {', '.join(unknown)}. Valid options: {', '.join(CHECK_REGISTRY)}")
    return requested


def run_checks(check_names: list[str], quiet: bool) -> list[dict]:
    results = []
    for name in check_names:
        module = CHECK_REGISTRY[name]
        if not quiet:
            print(f"[*] Running check: {name} ...")
        result = module.run()
        results.append(result)
        if not quiet:
            print(f"    -> {result['status']}: {result['summary']}")
    return results


def run_remediation(results: list[dict], apply_fixes: bool, quiet: bool) -> list[dict]:
    fixes_run = []
    already_run = set()
    for result in results:
        # normalize check name to its short remediation key, e.g.
        # "network_config" -> "network", "dns_connectivity" -> "dns"
        key = next((short for short in REMEDIATION_TRIGGERS if result["check"].startswith(short)), None)
        trigger = REMEDIATION_TRIGGERS.get(key) if key else None
        if not trigger:
            continue
        trigger_statuses, module = trigger
        if result["status"] not in trigger_statuses:
            continue
        if module in already_run:
            continue
        already_run.add(module)

        if not quiet:
            verb = "Applying" if apply_fixes else "Evaluating"
            print(f"[*] {verb} remediation: {module.__name__.split('.')[-1]} ...")
        fix_result = module.run(apply=apply_fixes)
        fixes_run.append(fix_result)
        if not quiet:
            print(f"    -> {fix_result['summary']}")
    return fixes_run


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    check_names = resolve_checks(args.checks)

    if not args.quiet:
        print("=" * 60)
        print("Automated IT Troubleshooting Toolkit")
        print("=" * 60)

    results = run_checks(check_names, args.quiet)
    remediation_results = run_remediation(results, args.apply_fixes, args.quiet)

    report = report_generator.build_report(results, remediation_results)

    os.makedirs(args.output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = os.path.join(args.output_dir, f"diagnostic_report_{timestamp}.json")
    md_path = os.path.join(args.output_dir, f"diagnostic_report_{timestamp}.md")

    report_generator.write_json(report, json_path)
    report_generator.write_markdown(report, md_path)

    if not args.quiet:
        print("-" * 60)
        print(f"Overall status: {report['overall_status']}")
        print(f"JSON report:     {json_path}")
        print(f"Markdown report: {md_path}")
        print("-" * 60)

    return STATUS_EXIT_CODE.get(report["overall_status"], 2)


if __name__ == "__main__":
    sys.exit(main())
