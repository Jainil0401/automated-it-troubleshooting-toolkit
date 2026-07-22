## Automated IT Troubleshooting Toolkit
`Python` · `PowerShell` · `Windows APIs (WMI/CIM)` · `GitHub`

A command-line diagnostics and remediation toolkit that automates 10+ system health checks — CPU/memory, disk health, IP configuration, DNS connectivity, network latency, running services, and installed software inventory — and turns the results into a structured report with root-cause analysis and recommended (or automatically applied) fixes.

`Python` `PowerShell` `Windows Management Instrumentation` `Argparse` `JSON/Markdown Reporting`

### The Problem

Help-desk tickets follow the same first ten minutes over and over: is the CPU/RAM pegged, is the disk full, is DHCP broken, is DNS resolving, is the gateway even reachable? A technician does this manually, ticket after ticket, largely by muscle memory. This project automates that first-response triage into a single command, so a technician (or an end user, with guidance) gets an instant, structured answer — plus the option to auto-apply the safe, standard fixes — instead of re-running the same seven commands from scratch every time.

Built the way real internal IT tooling is structured: modular checks with a shared contract, dry-run-by-default remediation, and both machine-readable (JSON) and human-readable (Markdown) reports — not a single monolithic script.

### Architecture

```
+-------------+       +-------------+       +-------------+       +-------------+
| DIAGNOSTICS |       | REMEDIATION |       |   REPORTS   |       |     CLI     |
|             |  -->  |             |  -->  |             |  -->  |             |
| 7 checks    |       | 3 fixes     |       | JSON + MD   |       | toolkit.py  |
+-------------+       +-------------+       +-------------+       +-------------+
 Collect data       Dry-run/apply      Structured output      Orchestrates all
```

| Layer | What happens |
|---|---|
| 🔍 **Diagnostics** | 7 independent checks query Windows via PowerShell/CIM (with stdlib fallbacks for cross-platform testing): CPU/memory load, disk free space + physical disk health, IP configuration, DNS resolution, gateway/internet latency, critical service status, and installed software inventory. |
| 🛠️ **Remediation** | 3 automated fixes for the most common tickets — network reset (flush DNS, release/renew DHCP, Winsock reset), disk cleanup (temp files + Recycle Bin), and performance triage (startup program audit, ARP cache clear). **Dry-run by default** — nothing changes unless `--apply-fixes` is passed. |
| 📄 **Reports** | Every run produces a timestamped JSON report (for ticketing systems/dashboards) and a Markdown report (for attaching to a ticket or emailing a user), each with an overall status, per-check root-cause summary, and recommended action. |
| 💻 **CLI** | `toolkit.py` orchestrates checks, decides which remediations to run based on results, and writes both report formats — usable interactively or from a scheduled task. |

### What It Does

- **Automated system diagnostics** — CPU/memory utilization, disk health (free space *and* physical disk S.M.A.R.T.-style status), IP configuration, DNS connectivity, network latency (gateway vs. internet, to isolate local vs. ISP issues), critical Windows service status, and installed software inventory against a configurable watch-list.
- **Root-cause reporting, not just raw data** — each check classifies itself as `OK` / `WARNING` / `CRITICAL` / `ERROR` against sensible thresholds and explains *why* (e.g. "Wi-Fi has an APIPA address — DHCP likely failed") plus a concrete recommended action.
- **Scripted automated fixes** — for network failures, low disk space, and performance degradation, following the exact sequence a technician would run manually (`ipconfig /flushdns` → `/release` → `/renew` → `netsh winsock reset`, temp file + Recycle Bin cleanup, startup program audit).
- **Two ways to run it** — a Python CLI for orchestration and reporting, and standalone PowerShell scripts in `scripts/powershell/` for technicians who want to run a single check/fix directly, no Python required.

### Sample Output

See [`sample_reports/sample_diagnostic_report.md`](sample_reports/sample_diagnostic_report.md) for a full example report (disk warning, DHCP/DNS issue, and the recommended fixes the toolkit generated for them).

### Tech Stack

| Layer | Tool |
|---|---|
| Orchestration & CLI | Python 3.10+ (argparse, subprocess, dataclasses) |
| System data collection | PowerShell, Windows Management Instrumentation (WMI/CIM) |
| Standalone scripts | PowerShell (`.ps1`), runnable independent of Python |
| Reporting | JSON (machine-readable), Markdown (human-readable) |
| Testing | pytest (platform-independent logic tests) |
| Version control | Git + GitHub |

### Project Structure

```
automated-it-troubleshooting-toolkit/
├── src/
│   ├── toolkit.py                  # CLI entry point
│   ├── diagnostics/
│   │   ├── _shell.py               # shared subprocess/PowerShell helper
│   │   ├── cpu_memory.py
│   │   ├── disk_health.py
│   │   ├── network_config.py
│   │   ├── dns_check.py
│   │   ├── latency_check.py
│   │   ├── services_check.py
│   │   └── software_inventory.py
│   ├── remediation/
│   │   ├── network_fix.py
│   │   ├── disk_cleanup.py
│   │   └── performance_fix.py
│   └── reports/
│       └── report_generator.py
├── scripts/
│   └── powershell/
│       ├── Get-SystemHealth.ps1
│       ├── Get-NetworkDiagnostics.ps1
│       ├── Repair-NetworkConnection.ps1
│       └── Clear-DiskSpace.ps1
├── tests/
│   └── test_diagnostics.py
├── sample_reports/
│   └── sample_diagnostic_report.md
├── docs/
│   └── architecture.md
├── reports/                        # generated reports land here (gitignored)
├── requirements.txt
├── LICENSE
└── README.md
```

### How to Run

**1. Clone the repo**
```bash
git clone https://github.com/your-username/automated-it-troubleshooting-toolkit.git
cd automated-it-troubleshooting-toolkit
```

**2. Run all diagnostics (report only, nothing is changed)**
```bash
python src/toolkit.py
```

**3. Run a subset of checks**
```bash
python src/toolkit.py --checks cpu,disk,dns,network
```

**4. Run diagnostics AND apply the safe automated fixes**
```bash
python src/toolkit.py --apply-fixes
```

**5. Or run a single standalone PowerShell script** (no Python needed)
```powershell
.\scripts\powershell\Get-SystemHealth.ps1
.\scripts\powershell\Get-NetworkDiagnostics.ps1
.\scripts\powershell\Repair-NetworkConnection.ps1   # requires an elevated session
```

Reports are written to `./reports/diagnostic_report_<timestamp>.{json,md}`. Exit code is `0` (all OK), `1` (warnings present), or `2` (critical/error present) — convenient for wiring into a scheduled task or monitoring pipeline.

### Running Tests

```bash
pip install pytest
pytest tests/ -v
```

### Why This Project Exists

Built as a portfolio project to demonstrate practical IT support and desktop support automation skills relevant to Help Desk, IT Technician, and Support Engineer roles: structured, ticket-driven troubleshooting logic, Windows systems administration via PowerShell/WMI, safe automation of common remediation steps, and clear, actionable technical reporting — turning the manual first ten minutes of a support ticket into a single repeatable, auditable command.

*Author: Jainil Patel*
