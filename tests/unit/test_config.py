from pathlib import Path

import pytest

from video_editor.core.config import load_settings
from video_editor.core.errors import ConfigurationError


def test_load_default_configuration() -> None:
    settings = load_settings()
    assert settings.application.local_only is True
    assert settings.tools.ffmpeg.executable == "ffmpeg"


def test_default_configuration_is_independent_of_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert load_settings().application.name == "AI Video Editor"


def test_environment_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VIDEO_EDITOR_WORKSPACE", "custom-workspace")
    monkeypatch.setenv("FFMPEG_PATH", "C:/tools/ffmpeg.exe")
    settings = load_settings()
    assert settings.workspace.directory == Path("custom-workspace")
    assert settings.tools.ffmpeg.executable == "C:/tools/ffmpeg.exe"


def test_invalid_configuration_is_reported(tmp_path: Path) -> None:
    config = tmp_path / "invalid.toml"
    config.write_text('[application]\nlocal_only = "yes"\n', encoding="utf-8")
    with pytest.raises(ConfigurationError, match="validation failed"):
        load_settings(config)
