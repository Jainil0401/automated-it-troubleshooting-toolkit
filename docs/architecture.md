# Architecture

## Design goals

- **Non-destructive by default.** Every remediation module runs in dry-run
  mode unless `--apply-fixes` is explicitly passed. Nothing is deleted or
  changed just by running a diagnostic scan.
- **Cross-platform where reasonable.** Core logic (thresholds, report
  building) is pure Python and platform-independent. OS-specific data
  collection is isolated in `diagnostics/_shell.py` so the Windows-only
  paths (WMI/CIM via PowerShell) degrade gracefully instead of crashing
  when run on Linux/macOS during development or CI.
- **One contract, many checks.** Every diagnostic module returns the same
  shape (`check`, `status`, `summary`, `details`, `recommendation`), so
  adding a new check never requires touching the CLI, the remediation
  engine, or the report generator.

## Data flow

```
                    ┌────────────────────┐
                    │      toolkit.py     │   CLI entry point
                    │   (argparse driver)  │
                    └──────────┬───────────┘
                               │
             ┌─────────────────┼─────────────────┐
             ▼                                   ▼
   ┌───────────────────┐               ┌──────────────────────┐
   │   diagnostics/*    │               │   remediation/*        │
   │ cpu_memory          │  results ->  │ network_fix            │
   │ disk_health          │───────────▶│ disk_cleanup            │
   │ network_config       │  triggers   │ performance_fix         │
   │ dns_check             │  fixes      │  (dry-run by default)   │
   │ latency_check          │            └───────────┬────────────┘
   │ services_check          │                        │
   │ software_inventory        │                        │
   └────────────┬───────────────┘                        │
                │                                        │
                ▼                                        ▼
                       ┌────────────────────────────┐
                       │   reports/report_generator  │
                       │  -> JSON (machine readable)  │
                       │  -> Markdown (human readable) │
                       └────────────────────────────┘
```

## Why PowerShell *and* Python

Python orchestrates the run, applies status thresholds, and builds reports
— it's a better fit for that logic than PowerShell, and it's what most
ticketing/RMM integrations expect to call. But the actual system data on
Windows (CIM/WMI classes, `Get-NetIPConfiguration`, `Get-Volume`,
`Get-Service`) is most reliably queried through PowerShell cmdlets, so the
Python diagnostic modules shell out to small PowerShell snippets via
`diagnostics/_shell.py::run_powershell`.

The `scripts/powershell/` folder also ships each core check/fix as a
**standalone `.ps1` script** with no Python dependency at all, for
technicians who prefer to run something directly, or for deployment via
Group Policy / Intune / a scheduled task where invoking Python isn't
convenient.

## Extending the toolkit

To add a new check:

1. Create `src/diagnostics/my_check.py` with a `run() -> dict` function
   returning the standard shape.
2. Register it in `CHECK_REGISTRY` in `src/toolkit.py`.
3. (Optional) Add a remediation module and wire it into
   `REMEDIATION_TRIGGERS`.

No other file needs to change — the CLI, dry-run/apply-fixes logic, and
both report formats pick up new checks automatically.
