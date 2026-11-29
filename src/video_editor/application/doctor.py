"""Read-only diagnostics for local development prerequisites."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any

import psutil

from video_editor import __version__
from video_editor.core.config import Settings


def _tool_check(executable: str) -> dict[str, Any]:
    path = shutil.which(executable)
    result: dict[str, Any] = {"available": path is not None, "path": path}
    if path:
        try:
            completed = subprocess.run(
                [path, "-version"], capture_output=True, text=True, timeout=5, check=False
            )
            result["version"] = (completed.stdout or completed.stderr).splitlines()[0]
        except (OSError, subprocess.TimeoutExpired) as exc:
            result["version_error"] = str(exc)
    return result


def _capcut_installation() -> dict[str, Any]:
    candidates = [
        Path(root) / "CapCut" / "Apps" / "CapCut.exe"
        for root in (os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", ""))
        if root
    ]
    for path in candidates:
        if path.is_file():
            return {"installed": True, "path": str(path), "version": None}
    return {"installed": False, "path": None, "version": None}


def run_doctor(settings: Settings) -> dict[str, Any]:
    """Return machine-readable diagnostics without modifying user projects."""
    is_windows = platform.system() == "Windows"
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    default_projects = (
        Path(local_app_data) / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
        if local_app_data
        else None
    )
    configured = settings.integrations["capcut"].projects_directory
    projects_path = Path(configured).expanduser() if configured else default_projects
    processes = sorted(
        {
            proc.info["name"] or "CapCut"
            for proc in psutil.process_iter(["name"])
            if proc.info["name"] and "capcut" in proc.info["name"].lower()
        }
    )
    return {
        "project_version": __version__,
        "platform": {
            "system": platform.system(),
            "release": platform.release() if is_windows else None,
            "version": platform.version() if is_windows else None,
            "architecture": platform.machine(),
            "python": platform.python_version(),
        },
        "tools": {
            "ffmpeg": _tool_check(settings.tools.ffmpeg.executable),
            "ffprobe": _tool_check(settings.tools.ffprobe.executable),
        },
        "capcut": {
            **_capcut_installation(),
            "processes_detected": processes,
            "projects_directory": str(projects_path) if projects_path else None,
            "projects_directory_exists": bool(projects_path and projects_path.is_dir()),
        },
        "notes": ["Diagnostics are read-only; project files are not opened or modified."],
    }
