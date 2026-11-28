"""Validated project configuration and environment overrides."""

from __future__ import annotations

import os
import tomllib
from importlib.resources import files
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, StrictBool, ValidationError

from video_editor.core.errors import ConfigurationError


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ApplicationSettings(StrictModel):
    name: str = "AI Video Editor"
    local_only: StrictBool = True


class WorkspaceSettings(StrictModel):
    directory: Path = Path("workspace")


class CapCutSettings(StrictModel):
    enabled: bool = True
    projects_directory: str = ""
    execution_mode: str = "auto"
    allow_unknown_schema: bool = False
    allow_direct_write_when_open: bool = False


class ToolSettings(StrictModel):
    executable: str


class ToolsSettings(StrictModel):
    ffmpeg: ToolSettings = Field(default_factory=lambda: ToolSettings(executable="ffmpeg"))
    ffprobe: ToolSettings = Field(default_factory=lambda: ToolSettings(executable="ffprobe"))


class LoggingSettings(StrictModel):
    level: str = "INFO"
    directory: Path = Path("workspace/logs")


class Settings(StrictModel):
    application: ApplicationSettings = Field(default_factory=ApplicationSettings)
    workspace: WorkspaceSettings = Field(default_factory=WorkspaceSettings)
    integrations: dict[str, CapCutSettings] = Field(
        default_factory=lambda: {"capcut": CapCutSettings()}
    )
    tools: ToolsSettings = Field(default_factory=ToolsSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)


def _default_config_path() -> Path:
    """Find bundled defaults independently of the current working directory."""
    packaged = files("video_editor").joinpath("default.toml")
    if packaged.is_file():
        return Path(str(packaged))
    return Path(__file__).resolve().parents[3] / "config" / "default.toml"


def load_settings(config_path: Path | None = None) -> Settings:
    """Load defaults, a TOML file, and supported environment overrides."""
    path = config_path or _default_config_path()
    try:
        with path.open("rb") as config_file:
            data = tomllib.load(config_file)
    except FileNotFoundError as exc:
        raise ConfigurationError(f"Configuration file not found: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigurationError(f"Invalid TOML in {path}: {exc}") from exc

    workspace = os.getenv("VIDEO_EDITOR_WORKSPACE")
    drafts = os.getenv("CAPCUT_PROJECTS_DIR")
    ffmpeg = os.getenv("FFMPEG_PATH")
    ffprobe = os.getenv("FFPROBE_PATH")
    if workspace:
        data.setdefault("workspace", {})["directory"] = workspace
    if drafts:
        data.setdefault("integrations", {}).setdefault("capcut", {})["projects_directory"] = drafts
    if ffmpeg:
        data.setdefault("tools", {}).setdefault("ffmpeg", {})["executable"] = ffmpeg
    if ffprobe:
        data.setdefault("tools", {}).setdefault("ffprobe", {})["executable"] = ffprobe

    try:
        return Settings.model_validate(data)
    except ValidationError as exc:
        raise ConfigurationError(f"Configuration validation failed: {exc}") from exc
