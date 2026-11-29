"""Validated and layered application configuration."""

from __future__ import annotations

import os
import tomllib
from importlib.resources import files
from pathlib import Path
from typing import Annotated, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints, ValidationError

from video_editor.core.errors import ConfigurationError

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
ExecutionMode = Literal["auto", "offline", "live"]
ExecutableName = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)]
CapCutVersion = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=1,
        pattern=r"^\d+(?:\.\d+){1,3}(?:[-+][A-Za-z0-9.-]+)?$",
    ),
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ApplicationSettings(StrictModel):
    name: str = "AI Video Editor"
    local_only: Literal[True] = True


class WorkspaceSettings(StrictModel):
    directory: Path = Path("workspace")


class CapCutSettings(StrictModel):
    enabled: StrictBool = True
    projects_directory: Path | None = None
    execution_mode: ExecutionMode = "auto"
    version: CapCutVersion | None = None
    allow_unknown_schema: Literal[False] = False
    allow_direct_write_when_open: Literal[False] = False


class IntegrationsSettings(StrictModel):
    capcut: CapCutSettings = Field(default_factory=CapCutSettings)


class ToolSettings(StrictModel):
    executable: ExecutableName


class ToolsSettings(StrictModel):
    ffmpeg: ToolSettings = Field(default_factory=lambda: ToolSettings(executable="ffmpeg"))
    ffprobe: ToolSettings = Field(default_factory=lambda: ToolSettings(executable="ffprobe"))


class LoggingSettings(StrictModel):
    level: LogLevel = "INFO"
    directory: Path = Path("workspace/logs")


class Settings(StrictModel):
    application: ApplicationSettings = Field(default_factory=ApplicationSettings)
    workspace: WorkspaceSettings = Field(default_factory=WorkspaceSettings)
    integrations: IntegrationsSettings = Field(default_factory=IntegrationsSettings)
    tools: ToolsSettings = Field(default_factory=ToolsSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)


class SettingsOverrides(StrictModel):
    workspace: Path | None = None
    ffmpeg: ExecutableName | None = None
    ffprobe: ExecutableName | None = None
    capcut_projects_directory: Path | None = None
    capcut_version: CapCutVersion | None = None
    execution_mode: ExecutionMode | None = None
    log_level: LogLevel | None = None


def _default_config_path() -> Path:
    """Find bundled defaults independently of the process working directory."""
    packaged = files("video_editor").joinpath("default.toml")
    if packaged.is_file():
        return Path(str(packaged))
    return Path(__file__).resolve().parents[3] / "config" / "default.toml"


def machine_local_config_path() -> Path:
    """Return the ignored, machine-specific configuration path."""
    return Path(__file__).resolve().parents[3] / "config" / "local.toml"


def _read_toml(path: Path) -> dict[str, object]:
    try:
        with path.open("rb") as config_file:
            return tomllib.load(config_file)
    except FileNotFoundError as exc:
        raise ConfigurationError(f"Configuration file not found: {path}") from exc
    except PermissionError as exc:
        raise ConfigurationError(f"Permission denied reading configuration file: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigurationError(f"Invalid TOML in {path}: {exc}") from exc
    except OSError as exc:
        raise ConfigurationError(f"Cannot read configuration file {path}: {exc.strerror}") from exc


def _merge(base: dict[str, object], overlay: dict[str, object]) -> dict[str, object]:
    merged = dict(base)
    for key, value in overlay.items():
        previous = merged.get(key)
        if isinstance(previous, dict) and isinstance(value, dict):
            merged[key] = _merge(previous, value)
        else:
            merged[key] = value
    return merged


def _apply_environment(data: dict[str, object]) -> None:
    workspace = os.getenv("VIDEO_EDITOR_WORKSPACE")
    drafts = os.getenv("CAPCUT_PROJECTS_DIR")
    capcut_version = os.getenv("CAPCUT_VERSION")
    ffmpeg = os.getenv("FFMPEG_PATH")
    ffprobe = os.getenv("FFPROBE_PATH")
    workspace_config = data.get("workspace")
    if not isinstance(workspace_config, dict):
        workspace_config = None
    integrations = data.get("integrations")
    if not isinstance(integrations, dict):
        integrations = None
    capcut = integrations.get("capcut") if integrations is not None else None
    if not isinstance(capcut, dict):
        capcut = None
    tools = data.get("tools")
    if not isinstance(tools, dict):
        tools = None
    if workspace:
        if workspace_config is not None:
            cast(dict[str, object], workspace_config)["directory"] = workspace
    if drafts and capcut is not None:
        capcut["projects_directory"] = drafts
    if capcut_version and capcut is not None:
        capcut["version"] = capcut_version
    if ffmpeg and tools is not None and isinstance(tools.get("ffmpeg"), dict):
        cast(dict[str, object], tools["ffmpeg"])["executable"] = ffmpeg
    if ffprobe and tools is not None and isinstance(tools.get("ffprobe"), dict):
        cast(dict[str, object], tools["ffprobe"])["executable"] = ffprobe


def _apply_overrides(data: dict[str, object], overrides: SettingsOverrides) -> None:
    workspace_config = data.get("workspace")
    tools = data.get("tools")
    integrations = data.get("integrations")
    workspace_table = (
        cast(dict[str, object], workspace_config) if isinstance(workspace_config, dict) else None
    )
    tools_table = cast(dict[str, object], tools) if isinstance(tools, dict) else None
    integrations_table = (
        cast(dict[str, object], integrations) if isinstance(integrations, dict) else None
    )
    capcut_value = integrations_table.get("capcut") if integrations_table is not None else None
    capcut = cast(dict[str, object], capcut_value) if isinstance(capcut_value, dict) else None
    if overrides.workspace is not None and workspace_table is not None:
        workspace_table["directory"] = str(overrides.workspace)
    if (
        overrides.ffmpeg is not None
        and tools_table is not None
        and isinstance(tools_table.get("ffmpeg"), dict)
    ):
        cast(dict[str, object], tools_table["ffmpeg"])["executable"] = overrides.ffmpeg
    if (
        overrides.ffprobe is not None
        and tools_table is not None
        and isinstance(tools_table.get("ffprobe"), dict)
    ):
        cast(dict[str, object], tools_table["ffprobe"])["executable"] = overrides.ffprobe
    if capcut is not None:
        if overrides.capcut_projects_directory is not None:
            capcut["projects_directory"] = str(overrides.capcut_projects_directory)
        if overrides.capcut_version is not None:
            capcut["version"] = overrides.capcut_version
        if overrides.execution_mode is not None:
            capcut["execution_mode"] = overrides.execution_mode
    logging_value = data.get("logging")
    logging_table = (
        cast(dict[str, object], logging_value) if isinstance(logging_value, dict) else None
    )
    if overrides.log_level is not None and logging_table is not None:
        logging_table["level"] = overrides.log_level


def _resolve_path(path: Path, working_directory: Path) -> Path:
    expanded = path.expanduser()
    return (expanded if expanded.is_absolute() else working_directory / expanded).resolve(
        strict=False
    )


def load_settings(
    config_path: Path | None = None,
    overrides: SettingsOverrides | None = None,
) -> Settings:
    """Merge defaults, ignored machine-local config, custom config, env, then CLI overrides."""
    default_data = _read_toml(_default_config_path())
    data = default_data

    local_path = machine_local_config_path()
    if local_path.is_file():
        data = _merge(data, _read_toml(local_path))
    if config_path is not None:
        custom_path = config_path.expanduser()
        if not custom_path.is_absolute():
            custom_path = Path.cwd() / custom_path
        data = _merge(data, _read_toml(custom_path))

    _apply_environment(data)
    if overrides is not None:
        _apply_overrides(data, overrides)

    integrations_data = data.get("integrations")
    capcut_data = integrations_data.get("capcut") if isinstance(integrations_data, dict) else None
    if isinstance(capcut_data, dict) and capcut_data.get("projects_directory") == "":
        capcut_data["projects_directory"] = None

    try:
        settings = Settings.model_validate(data)
    except ValidationError as exc:
        errors = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in exc.errors(include_input=False)
        )
        raise ConfigurationError(f"Configuration validation failed: {errors}") from exc

    cwd = Path.cwd()
    settings.workspace.directory = _resolve_path(settings.workspace.directory, cwd)
    settings.logging.directory = _resolve_path(settings.logging.directory, cwd)
    if settings.integrations.capcut.projects_directory is not None:
        settings.integrations.capcut.projects_directory = _resolve_path(
            settings.integrations.capcut.projects_directory, cwd
        )
    return settings
