"""
Internal helper for safely invoking OS commands / PowerShell cmdlets.

Centralizing subprocess calls here means every diagnostic module gets the
same timeout handling, error capture, and (on non-Windows platforms during
local development/testing) a predictable "unsupported platform" response
instead of a crash.
"""
from __future__ import annotations

import platform
import subprocess
from dataclasses import dataclass


@dataclass
class CommandResult:
    ok: bool
    stdout: str = ""
    stderr: str = ""
    error: str | None = None


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def run_command(args: list[str], timeout: int = 15) -> CommandResult:
    """Run a plain shell command (e.g. ipconfig, ping) and capture output."""
    try:
        completed = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return CommandResult(
            ok=completed.returncode == 0,
            stdout=completed.stdout.strip(),
            stderr=completed.stderr.strip(),
        )
    except FileNotFoundError:
        return CommandResult(ok=False, error=f"Command not found: {args[0]}")
    except subprocess.TimeoutExpired:
        return CommandResult(ok=False, error=f"Command timed out after {timeout}s: {' '.join(args)}")
    except Exception as exc:  # noqa: BLE001 - surfaced to caller as diagnostic data
        return CommandResult(ok=False, error=str(exc))


def run_powershell(script: str, timeout: int = 20) -> CommandResult:
    """
    Run a PowerShell snippet or point at a .ps1 file.

    On Windows this shells out to `powershell -NoProfile -Command <script>`.
    On non-Windows platforms (Linux/macOS), PowerShell may still be present
    as `pwsh` (PowerShell Core) - we try that first, then fall back to a
    clear "unsupported" result so the toolkit degrades gracefully instead
    of throwing during local development.
    """
    if is_windows():
        return run_command(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], timeout)

    # Try PowerShell Core if it's installed for cross-platform testing.
    result = run_command(["pwsh", "-NoProfile", "-Command", script], timeout)
    if result.error and "not found" in result.error:
        return CommandResult(
            ok=False,
            error="PowerShell is not available on this platform. This check is designed for Windows.",
        )
    return result


def run_powershell_file(path: str, args: list[str] | None = None, timeout: int = 30) -> CommandResult:
    """Run a .ps1 script file directly, e.g. scripts/powershell/Get-SystemHealth.ps1"""
    args = args or []
    exe = "powershell" if is_windows() else "pwsh"
    return run_command(
        [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path, *args],
        timeout,
    )
