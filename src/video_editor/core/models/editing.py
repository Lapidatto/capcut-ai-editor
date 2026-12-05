"""Editor-independent timeline edit plans and results."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_1X_DURATION_ROUNDING_US = 1


class EditingModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RemoveInterval(EditingModel):
    start_us: int = Field(ge=0)
    end_us: int = Field(gt=0)
    duration_us: int = Field(gt=0)
    reason: str | None = None
    frame_start: int | None = Field(default=None, ge=0)
    frame_end: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_duration(self) -> RemoveInterval:
        if self.end_us <= self.start_us or self.duration_us != self.end_us - self.start_us:
            raise ValueError("Remove interval duration must equal end_us - start_us")
        if (self.frame_start is None) != (self.frame_end is None):
            raise ValueError("Frame boundaries must be supplied together")
        if (
            self.frame_start is not None
            and self.frame_end is not None
            and self.frame_end <= self.frame_start
        ):
            raise ValueError("Frame end must be after frame start")
        return self


class KeepSegment(EditingModel):
    original_segment_id: str
    segment_id: str
    asset_id: str
    source_start_us: int = Field(ge=0)
    source_duration_us: int = Field(gt=0)
    timeline_start_us: int = Field(ge=0)
    timeline_duration_us: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_duration(self) -> KeepSegment:
        if abs(self.source_duration_us - self.timeline_duration_us) > MAX_1X_DURATION_ROUNDING_US:
            raise ValueError("Only 1x source and timeline durations can be planned")
        return self


class MediaIdentity(EditingModel):
    canonical_path: Path
    size_bytes: int = Field(ge=0)
    modified_time_ns: int = Field(ge=0)
    file_id: int | None = Field(default=None, ge=0)


class CutPlan(EditingModel):
    schema_version: Literal["1.0"] = "1.0"
    plan_id: UUID
    status: Literal["READY", "NO_CHANGES"]
    project_id: str
    project_name: str
    project_path: Path | None = None
    project_fingerprint: str
    original_duration_us: int = Field(gt=0)
    expected_duration_us: int = Field(gt=0)
    total_removed_us: int = Field(ge=0)
    frame_rate: Decimal = Field(gt=0)
    remove_intervals: list[RemoveInterval] = Field(default_factory=list)
    keep_segments: list[KeepSegment] = Field(default_factory=list)
    media_identity: MediaIdentity
    max_removal_ratio: Decimal = Field(gt=0, le=Decimal("0.7"))
    warnings: list[str] = Field(default_factory=list)
    profile: str | None = None
    effective_configuration: dict[str, str | int | float] | None = None
    analysis_operation_id: UUID | None = None

    @model_validator(mode="after")
    def validate_plan_totals(self) -> CutPlan:
        if self.total_removed_us != sum(item.duration_us for item in self.remove_intervals):
            raise ValueError("total_removed_us must equal the sum of removal intervals")
        if self.expected_duration_us != self.original_duration_us - self.total_removed_us:
            raise ValueError("expected duration must equal original duration minus removals")
        if (self.status == "NO_CHANGES") != (self.total_removed_us == 0):
            raise ValueError("NO_CHANGES plans must have no removal intervals")
        if self.expected_duration_us <= 0:
            raise ValueError("A cut plan must preserve a non-empty timeline")
        if len({item.segment_id for item in self.keep_segments}) != len(self.keep_segments):
            raise ValueError("Keep segment IDs must be unique")
        return self


class EditOperationResult(EditingModel):
    schema_version: Literal["1.0"] = "1.0"
    status: Literal[
        "SUCCESS", "NO_CHANGES", "DRY_RUN", "BLOCKED", "FAILED", "ROLLED_BACK", "RECOVERY_REQUIRED"
    ]
    operation: Literal["plan_cuts", "apply_cuts"]
    operation_id: UUID
    project_id: str
    original_duration_us: int = Field(ge=0)
    final_duration_us: int = Field(ge=0)
    final_duration_is_estimate: bool = False
    planned_cuts: int = Field(default=0, ge=0)
    planned_removed_duration_us: int = Field(default=0, ge=0)
    removed_duration_us: int = Field(ge=0)
    cuts_applied: int = Field(ge=0)
    segments_before: int = Field(ge=0)
    segments_after: int = Field(ge=0)
    backup_id: str | None = None
    structural_validation: Literal["PASSED", "FAILED", "NOT_PERFORMED"]
    editor_validation: Literal["PASSED", "NOT_PERFORMED"] = "NOT_PERFORMED"
    project_changed: bool = False
    recovered: bool = False
    recovery_available: bool = False
    error_code: str | None = None
    message: str | None = None
    warnings: list[str] = Field(default_factory=list)


class SilenceRemovalResult(EditingModel):
    """Compact result for the unified silence-removal application use case."""

    schema_version: Literal["1.0"] = "1.0"
    operation: Literal["remove_silence"] = "remove_silence"
    operation_id: UUID
    analysis_operation_id: UUID | None = None
    status: Literal["SUCCESS", "NO_CHANGES", "DRY_RUN"]
    project_id: str
    project_name: str
    profile: str
    original_duration_us: int = Field(ge=0)
    final_duration_us: int = Field(ge=0)
    final_duration_is_estimate: bool = False
    detected_silences: int = Field(ge=0)
    mapped_silences: int = Field(ge=0)
    planned_cuts: int = Field(ge=0)
    cuts_applied: int = Field(ge=0)
    planned_removed_duration_us: int = Field(default=0, ge=0)
    removed_duration_us: int = Field(ge=0)
    segments_before: int = Field(ge=0)
    segments_after: int = Field(ge=0)
    backup_id: str | None = None
    structural_validation: Literal["PASSED", "NOT_PERFORMED"]
    project_changed: bool = False
    recovered: bool = False
    recovery_available: bool = False
    no_changes_reason: Literal["NO_SILENCE_DETECTED", "NO_REMOVABLE_INTERVAL"] | None = None
    stage_durations_ms: dict[str, int] = Field(default_factory=dict)
    total_duration_ms: int = Field(ge=0)
    warnings: list[str] = Field(default_factory=list)
