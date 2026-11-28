"""Editor-independent project and compatibility models."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from video_editor.core.models.capabilities import CapabilityReport
from video_editor.core.models.media import MediaAsset
from video_editor.core.models.timeline import TimelineSnapshot


class DomainModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProjectReference(DomainModel):
    editor: str
    project_id: str | None = None
    project_name: str | None = None
    project_path: Path
    created_at: str | None = None
    updated_at: str | None = None
    duration_us: int | None = Field(default=None, ge=0)
    source_version: str | None = None
    discovery_status: str = "AVAILABLE"

    @model_validator(mode="after")
    def validate_path_and_identity(self) -> ProjectReference:
        if not str(self.project_path).strip():
            raise ValueError("project_path must not be empty")
        if self.project_path.is_absolute() is False:
            raise ValueError("project_path must be absolute")
        return self


class ProjectSelector(DomainModel):
    project_name: str | None = None
    project_id: str | None = None
    project_path: Path | None = None

    @model_validator(mode="after")
    def require_one_selector(self) -> ProjectSelector:
        provided = sum(
            value is not None for value in (self.project_name, self.project_id, self.project_path)
        )
        if provided != 1:
            raise ValueError("Provide exactly one project name, project ID, or project path")
        if self.project_name is not None and not self.project_name.strip():
            raise ValueError("project_name must not be empty")
        if self.project_id is not None and not self.project_id.strip():
            raise ValueError("project_id must not be empty")
        return self


FeatureStatus = Literal["DETECTED", "NOT_DETECTED", "NOT_VERIFIED"]


class DetectedFeature(DomainModel):
    feature: str
    status: FeatureStatus
    reason: str


class ProjectCompatibility(DomainModel):
    metadata_read_status: str
    timeline_read_status: str
    schema_status: str
    offline_poc_status: str
    production_write_status: str = "NOT_IMPLEMENTED"
    live_write_status: str = "NOT_VERIFIED"
    detected_features: list[DetectedFeature] = Field(default_factory=list)
    blocking_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    preliminary_silence_profile_status: str = "NOT_VERIFIED"


class ProjectSnapshot(DomainModel):
    schema_version: str = "1.0"
    editor: str
    editor_version: str | None = None
    editor_version_source: Literal["user_configuration", "runtime_observed", "unknown"] = "unknown"
    project_reference: ProjectReference
    project_fingerprint: str
    timeline: TimelineSnapshot
    media_assets: list[MediaAsset] = Field(default_factory=list)
    detected_features: list[DetectedFeature] = Field(default_factory=list)
    compatibility: ProjectCompatibility
    available_capabilities: CapabilityReport
    warnings: list[str] = Field(default_factory=list)
