"""
Network Latency Check
----------------------
Pings the default gateway and a public host to distinguish "local network
problem" from "internet/ISP problem" - a key first triage step for any
connectivity ticket.
"""
from __future__ import annotations

import platform
import re

from ._shell import run_command

PUBLIC_TEST_HOST = "8.8.8.8"
LATENCY_WARNING_MS = 100.0
LATENCY_CRITICAL_MS = 300.0


def _ping(host: str, count: int = 4) -> dict:
    if platform.system().lower() == "windows":
        args = ["ping", "-n", str(count), host]
    else:
        args = ["ping", "-c", str(count), host]

    result = run_command(args, timeout=15)
    if not result.ok and not result.stdout:
        return {"host": host, "reachable": False, "error": result.error or result.stderr or "No response"}

    output = result.stdout
    avg_ms = None
    packet_loss_pct = None

    avg_match = re.search(r"Average = (\d+)ms", output) or re.search(r"= [\d.]+/([\d.]+)/", output)
    if avg_match:
        avg_ms = float(avg_match.group(1))

    loss_match = re.search(r"\((\d+)% loss\)", output) or re.search(r"(\d+)% packet loss", output)
    if loss_match:
        packet_loss_pct = float(loss_match.group(1))

    reachable = packet_loss_pct is None or packet_loss_pct < 100
    return {
        "host": host,
        "reachable": reachable,
        "avg_latency_ms": avg_ms,
        "packet_loss_percent": packet_loss_pct,
        "raw_output": output[-400:],  # keep report readable
    }


def _default_gateway() -> str | None:
    if platform.system().lower() == "windows":
        result = run_command(["ipconfig"], timeout=10)
        match = re.search(r"Default Gateway[.\s]*: ([\d.]+)", result.stdout)
        return match.group(1) if match else None
    result = run_command(["ip", "route"], timeout=10)
    match = re.search(r"default via ([\d.]+)", result.stdout)
    return match.group(1) if match else None


def run() -> dict:
    gateway = _default_gateway()
    gateway_result = _ping(gateway) if gateway else {"host": None, "reachable": False, "error": "No gateway found"}
    internet_result = _ping(PUBLIC_TEST_HOST)

    status = "OK"
    notes = []

    if not gateway_result["reachable"]:
        status = "CRITICAL"
        notes.append("Default gateway is unreachable - local network connectivity is down.")
    if not internet_result["reachable"]:
        status = "CRITICAL"
        notes.append(f"{PUBLIC_TEST_HOST} is unreachable - internet connectivity is down.")

    for label, res in (("Gateway", gateway_result), ("Internet", internet_result)):
        avg = res.get("avg_latency_ms")
        if avg is not None:
            if avg >= LATENCY_CRITICAL_MS:
                status = "CRITICAL"
                notes.append(f"{label} latency is critically high ({avg}ms).")
            elif avg >= LATENCY_WARNING_MS:
                status = "WARNING" if status == "OK" else status
                notes.append(f"{label} latency is elevated ({avg}ms).")

    if not notes:
        notes.append("Gateway and internet hosts are reachable with normal latency.")

    recommendation = None
    if status != "OK":
        if not gateway_result["reachable"]:
            recommendation = "Check the physical/Wi-Fi connection, router power, and cabling first."
        elif not internet_result["reachable"]:
            recommendation = "Local network is fine; the issue is upstream - check modem/ISP status."
        else:
            recommendation = "High latency may indicate network congestion, a failing NIC, or Wi-Fi interference."

    return {
        "check": "network_latency",
        "status": status,
        "summary": " ".join(notes),
        "details": {"gateway": gateway_result, "internet": internet_result},
        "recommendation": recommendation,
    }
