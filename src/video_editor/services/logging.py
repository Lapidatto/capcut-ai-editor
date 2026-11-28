"""Explicit, repeatable logging setup for command execution."""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LoggingSetup:
    file_available: bool
    log_path: Path | None
    error: str | None = None


def configure_logging(level: str, directory: Path) -> LoggingSetup:
    """Set stderr logging and best-effort UTF-8 file logging without duplicate handlers."""
    logger = logging.getLogger("video_editor")
    logger.setLevel(level)
    logger.propagate = False
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setFormatter(formatter)
    logger.addHandler(stderr_handler)

    log_path = directory / "video-editor.log"
    try:
        directory.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
    except OSError as exc:
        return LoggingSetup(
            file_available=False,
            log_path=None,
            error=type(exc).__name__,
        )
    logger.addHandler(file_handler)
    return LoggingSetup(file_available=True, log_path=log_path)
