"""
Low Disk Space Remediation
---------------------------
Clears user/system temp directories and the Windows Recycle Bin - the
safe, non-destructive subset of what the built-in Disk Cleanup wizard
does - and reports how much space was reclaimed.
"""
from __future__ import annotations

import os
import shutil
import tempfile

from diagnostics._shell import is_windows, run_powershell


def _dir_size_bytes(path: str) -> int:
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path, onerror=lambda e: None):
        for name in filenames:
            try:
                total += os.path.getsize(os.path.join(dirpath, name))
            except OSError:
                continue
    return total


def _clear_temp_dir(path: str) -> tuple[int, int]:
    """Delete contents of a temp directory. Returns (files_removed, bytes_freed)."""
    freed = 0
    removed = 0
    if not os.path.isdir(path):
        return removed, freed

    for entry in os.listdir(path):
        full_path = os.path.join(path, entry)
        try:
            if os.path.isfile(full_path) or os.path.islink(full_path):
                size = os.path.getsize(full_path)
                os.remove(full_path)
                freed += size
                removed += 1
            elif os.path.isdir(full_path):
                size = _dir_size_bytes(full_path)
                shutil.rmtree(full_path, ignore_errors=True)
                freed += size
                removed += 1
        except (PermissionError, OSError):
            # Files in use are expected and safely skipped.
            continue
    return removed, freed


def run(apply: bool = False) -> dict:
    temp_paths = [tempfile.gettempdir()]
    if is_windows():
        windir = os.environ.get("WINDIR", r"C:\Windows")
        temp_paths.append(os.path.join(windir, "Temp"))

    planned_bytes = sum(_dir_size_bytes(p) for p in temp_paths if os.path.isdir(p))

    if not apply:
        return {
            "fix": "disk_cleanup",
            "applied": False,
            "actions_taken": [],
            "estimated_reclaimable_mb": round(planned_bytes / (1024**2), 1),
            "summary": f"Dry run only - approximately {round(planned_bytes / (1024**2), 1)} MB "
            "could be reclaimed from temp directories. Re-run with --apply-fixes to execute.",
        }

    actions_taken = []
    total_freed = 0
    for path in temp_paths:
        removed, freed = _clear_temp_dir(path)
        total_freed += freed
        actions_taken.append({"path": path, "items_removed": removed, "bytes_freed": freed})

    recycle_bin_note = None
    if is_windows():
        result = run_powershell("Clear-RecycleBin -Force -ErrorAction SilentlyContinue")
        recycle_bin_note = "Recycle Bin cleared." if result.ok else "Recycle Bin clear skipped/failed."

    return {
        "fix": "disk_cleanup",
        "applied": True,
        "actions_taken": actions_taken,
        "recycle_bin": recycle_bin_note,
        "total_freed_mb": round(total_freed / (1024**2), 1),
        "summary": f"Reclaimed approximately {round(total_freed / (1024**2), 1)} MB from temp directories.",
    }
