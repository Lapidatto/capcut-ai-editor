"""Helpers for resolving configured local executable names."""

from __future__ import annotations

import shutil
from pathlib import Path


def resolve_executable(configured_name: str) -> str | None:
    """Resolve PATH names and explicitly configured executable paths."""
    located = shutil.which(configured_name)
    if located is not None:
        return located
    candidate = Path(configured_name).expanduser()
    if candidate.is_file():
        return str(candidate.resolve())
    return None
