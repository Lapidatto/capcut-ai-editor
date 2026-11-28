"""Explicit logging setup; importing this module has no side effects."""

from __future__ import annotations

import logging
from pathlib import Path


def configure_logging(level: str, directory: Path) -> None:
    """Configure console and file logging when an application starts."""
    directory.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(directory / "video-editor.log", encoding="utf-8"),
        ],
        force=True,
    )
