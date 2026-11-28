"""Shared test configuration."""

from __future__ import annotations

from pathlib import Path

import pytest

from video_editor.core import config as config_module


@pytest.fixture(autouse=True)
def isolate_machine_configuration(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep unit tests independent of user settings and environment variables."""
    for name in (
        "VIDEO_EDITOR_WORKSPACE",
        "CAPCUT_PROJECTS_DIR",
        "CAPCUT_VERSION",
        "FFMPEG_PATH",
        "FFPROBE_PATH",
    ):
        monkeypatch.delenv(name, raising=False)

    monkeypatch.setattr(config_module, "machine_local_config_path", lambda: tmp_path / "local.toml")
