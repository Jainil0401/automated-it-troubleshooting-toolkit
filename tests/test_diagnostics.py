"""
Unit tests for the diagnostics package.

These tests focus on the pure-logic parts of each module (status
classification thresholds, report shape) rather than the live OS calls,
so they run identically on Windows, Linux, and macOS / in CI.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from diagnostics import cpu_memory, disk_health, dns_check  # noqa: E402
from reports import report_generator  # noqa: E402

REQUIRED_KEYS = {"check", "status", "summary", "details", "recommendation"}


def test_cpu_memory_returns_expected_shape():
    result = cpu_memory.run()
    assert REQUIRED_KEYS.issubset(result.keys())
    assert result["status"] in {"OK", "WARNING", "CRITICAL", "ERROR"}


def test_disk_health_returns_expected_shape():
    result = disk_health.run()
    assert REQUIRED_KEYS.issubset(result.keys())
    assert result["status"] in {"OK", "WARNING", "CRITICAL", "ERROR"}


def test_dns_check_returns_expected_shape():
    result = dns_check.run()
    assert REQUIRED_KEYS.issubset(result.keys())
    assert result["status"] in {"OK", "WARNING", "CRITICAL", "ERROR"}
    assert "results" in result["details"]


def test_report_overall_status_is_worst_case():
    fake_results = [
        {"check": "a", "status": "OK", "summary": "", "details": {}, "recommendation": None},
        {"check": "b", "status": "WARNING", "summary": "", "details": {}, "recommendation": None},
        {"check": "c", "status": "CRITICAL", "summary": "", "details": {}, "recommendation": None},
    ]
    report = report_generator.build_report(fake_results)
    assert report["overall_status"] == "CRITICAL"
    assert report["status_counts"] == {"OK": 1, "WARNING": 1, "CRITICAL": 1, "ERROR": 0}


def test_report_overall_status_ok_when_all_ok():
    fake_results = [
        {"check": "a", "status": "OK", "summary": "", "details": {}, "recommendation": None},
        {"check": "b", "status": "OK", "summary": "", "details": {}, "recommendation": None},
    ]
    report = report_generator.build_report(fake_results)
    assert report["overall_status"] == "OK"


def test_markdown_report_writes_file(tmp_path):
    fake_results = [
        {"check": "cpu_memory", "status": "OK", "summary": "All good.", "details": {}, "recommendation": None},
    ]
    report = report_generator.build_report(fake_results)
    out_path = tmp_path / "report.md"
    report_generator.write_markdown(report, str(out_path))
    content = out_path.read_text(encoding="utf-8")
    assert "IT Diagnostic Report" in content
    assert "Cpu Memory" in content


if __name__ == "__main__":
    import pytest

    raise SystemExit(pytest.main([__file__, "-v"]))
