from __future__ import annotations

from pathlib import Path

import pytest

from video_editor.core import config as config_module
from video_editor.core.config import SettingsOverrides, load_settings
from video_editor.core.errors import ConfigurationError


def test_load_defaults_without_machine_local_configuration() -> None:
    settings = load_settings()
    assert settings.application.local_only is True
    assert settings.tools.ffmpeg.executable
    assert settings.integrations.capcut.version is None
    assert settings.integrations.capcut.allow_unknown_schema is False


def test_default_configuration_is_independent_of_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert load_settings().application.name == "AI Video Editor"


def test_custom_partial_file_merges_with_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    custom = tmp_path / "custom settings.toml"
    custom.write_text('[workspace]\ndirectory = "work area"\n', encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    settings = load_settings(custom)

    assert settings.workspace.directory == (tmp_path / "work area").resolve()
    assert settings.tools.ffmpeg.executable
    assert settings.application.local_only is True


def test_machine_local_configuration_is_an_explicit_lower_precedence_layer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local = tmp_path / "local.toml"
    custom = tmp_path / "custom.toml"
    local.write_text('[application]\nname = "Machine local"\n', encoding="utf-8")
    custom.write_text('[application]\nname = "Custom"\n', encoding="utf-8")
    monkeypatch.setattr(config_module, "machine_local_config_path", lambda: local)

    assert load_settings(custom).application.name == "Custom"


def test_precedence_cli_over_environment_over_custom_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    custom = tmp_path / "custom.toml"
    custom.write_text('[workspace]\ndirectory = "file-workspace"\n', encoding="utf-8")
    monkeypatch.setenv("VIDEO_EDITOR_WORKSPACE", "environment-workspace")
    monkeypatch.setenv("FFMPEG_PATH", "C:/mídia tools/ffmpeg.exe")

    settings = load_settings(
        custom,
        SettingsOverrides(workspace=tmp_path / "cli-workspace", ffmpeg="cli-ffmpeg.exe"),
    )

    assert settings.workspace.directory == (tmp_path / "cli-workspace").resolve()
    assert settings.tools.ffmpeg.executable == "cli-ffmpeg.exe"


def test_environment_overrides_custom_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    custom = tmp_path / "custom.toml"
    custom.write_text('[tools.ffmpeg]\nexecutable = "file-ffmpeg"\n', encoding="utf-8")
    monkeypatch.setenv("FFMPEG_PATH", "D:/Vídeos e ferramentas/ffmpeg.exe")
    settings = load_settings(custom)
    assert settings.tools.ffmpeg.executable == "D:/Vídeos e ferramentas/ffmpeg.exe"


@pytest.mark.parametrize(
    "body",
    [
        '[integrations.capcut]\nexecution_mode = "remote"\n',
        '[logging]\nlevel = "TRACE"\n',
        "[application]\nlocal_only = false\n",
        "[integrations.capcut]\nallow_unknown_schema = true\n",
        "[integrations.capcut]\nallow_direct_write_when_open = true\n",
        '[tools.ffmpeg]\nexecutable = "   "\n',
        "[extra]\nvalue = true\n",
    ],
)
def test_unsafe_or_unknown_values_are_rejected(tmp_path: Path, body: str) -> None:
    custom = tmp_path / "invalid.toml"
    custom.write_text(body, encoding="utf-8")
    with pytest.raises(ConfigurationError, match="validation failed"):
        load_settings(custom)


def test_invalid_toml_is_reported(tmp_path: Path) -> None:
    custom = tmp_path / "broken.toml"
    custom.write_text("[application\nlocal_only = true", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Invalid TOML"):
        load_settings(custom)


def test_missing_custom_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="not found"):
        load_settings(tmp_path / "missing.toml")


def test_permission_error_is_reported(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    custom = tmp_path / "inaccessible.toml"
    custom.write_text("", encoding="utf-8")
    original_open = Path.open

    def open_path(path: Path, *args, **kwargs):
        if path == custom:
            raise PermissionError("denied")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_path)
    with pytest.raises(ConfigurationError, match="Permission denied"):
        load_settings(custom)


def test_other_file_system_errors_are_reported(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    custom = tmp_path / "unreadable.toml"
    original_open = Path.open

    def open_path(path: Path, *args, **kwargs):
        if path == custom:
            raise OSError("device unavailable")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_path)
    with pytest.raises(ConfigurationError, match="Cannot read configuration"):
        load_settings(custom)


def test_path_resolution_for_relative_projects_and_logs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    custom = tmp_path / "paths.toml"
    custom.write_text(
        '[integrations.capcut]\nprojects_directory = "projects folder"\n'
        '[logging]\ndirectory = "log folder"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    settings = load_settings(custom)
    assert (
        settings.integrations.capcut.projects_directory == (tmp_path / "projects folder").resolve()
    )
    assert settings.logging.directory == (tmp_path / "log folder").resolve()


def test_environment_application_tolerates_malformed_sections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VIDEO_EDITOR_WORKSPACE", "workspace")
    monkeypatch.setenv("CAPCUT_PROJECTS_DIR", "projects")
    monkeypatch.setenv("CAPCUT_VERSION", "9.9.0")
    monkeypatch.setenv("FFMPEG_PATH", "ffmpeg")
    monkeypatch.setenv("FFPROBE_PATH", "ffprobe")
    data: dict[str, object] = {"workspace": [], "integrations": [], "tools": []}
    config_module._apply_environment(data)
    assert data == {"workspace": [], "integrations": [], "tools": []}


def test_cli_override_application_covers_all_supported_values() -> None:
    data: dict[str, object] = {
        "workspace": {"directory": "default"},
        "tools": {"ffmpeg": {"executable": "ffmpeg"}, "ffprobe": {"executable": "ffprobe"}},
        "integrations": {"capcut": {"execution_mode": "auto"}},
        "logging": {"level": "INFO"},
    }
    config_module._apply_overrides(
        data,
        SettingsOverrides(
            workspace=Path("workspace"),
            ffmpeg="custom-ffmpeg",
            ffprobe="custom-ffprobe",
            capcut_projects_directory=Path("drafts"),
            capcut_version="9.9.0",
            execution_mode="offline",
            log_level="DEBUG",
        ),
    )
    assert data["workspace"]["directory"] == "workspace"
    assert data["tools"]["ffmpeg"]["executable"] == "custom-ffmpeg"
    assert data["tools"]["ffprobe"]["executable"] == "custom-ffprobe"
    assert data["integrations"]["capcut"]["execution_mode"] == "offline"
    assert data["integrations"]["capcut"]["projects_directory"] == "drafts"
    assert data["integrations"]["capcut"]["version"] == "9.9.0"
    assert data["logging"]["level"] == "DEBUG"


class SimpleResource:
    def __init__(self, path: Path) -> None:
        self.path = path

    def joinpath(self, _name: str) -> SimpleResource:
        return self

    def is_file(self) -> bool:
        return self.path.is_file()

    def __str__(self) -> str:
        return str(self.path)


def test_bundled_default_config_branch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    packaged = tmp_path / "packaged-default.toml"
    packaged.write_text("", encoding="utf-8")
    monkeypatch.setattr(config_module, "files", lambda _package: SimpleResource(packaged))
    assert config_module._default_config_path() == packaged


def test_missing_local_config_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    original_is_file = Path.is_file

    def without_local(path: Path) -> bool:
        if path.name == "local.toml":
            return False
        return original_is_file(path)

    monkeypatch.setattr(Path, "is_file", without_local)
    assert load_settings().integrations.capcut.version is None


def test_relative_custom_config_path_is_resolved_from_current_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "relative.toml").write_text('[application]\nname = "Relative"\n', encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert load_settings(Path("relative.toml")).application.name == "Relative"
