# IT Diagnostic Report

**Host:** `DESKTOP-4F2K9QX`
**OS:** Windows-10-10.0.19045-SP0
**Generated:** 2026-06-14T09:32:11+00:00
**Overall Status:** 🛑 **CRITICAL**

| OK | Warning | Critical | Error |
|----|---------|----------|-------|
| 4 | 2 | 1 | 0 |

## Diagnostic Results

### ✅ Cpu Memory — OK
CPU at 22.0% and memory at 61.4% are within normal range.

### 🛑 Disk Health — CRITICAL
Low free space on: C:. Physical disk 0 reports 'Warning'.

**Recommended action:** Run Disk Cleanup, clear temp/cache directories, or use the toolkit's 'disk_cleanup' remediation module to reclaim space. Back up data immediately and run a full disk diagnostic (chkdsk / manufacturer tool) — degraded health status can precede drive failure.

### ⚠️ Network Config — WARNING
Wi-Fi has an APIPA address (169.254.83.12) - DHCP likely failed.

**Recommended action:** Release/renew the IP lease (ipconfig /release then /renew), confirm the DHCP server is reachable, or apply a static IP if this segment does not use DHCP.

### ⚠️ Dns Connectivity — WARNING
Only 2/3 test hostnames resolved - intermittent DNS issues likely.

**Recommended action:** Check DNS server responsiveness and network stability; consider a secondary DNS server.

### ✅ Network Latency — OK
Gateway and internet hosts are reachable with normal latency.

### ✅ Running Services — OK
All 6 monitored services are running normally.

### ✅ Software Inventory — OK
47 applications found. All watch-list software present.

## Remediation Actions

### Network Fix — DRY RUN
Dry run only - re-run with --apply-fixes to execute these commands.

### Disk Cleanup — DRY RUN
Dry run only - approximately 1834.2 MB could be reclaimed from temp directories. Re-run with --apply-fixes to execute.

---
_Generated automatically by the Automated IT Troubleshooting Toolkit._
