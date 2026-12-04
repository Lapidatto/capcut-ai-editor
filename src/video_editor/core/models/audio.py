"""Editor-independent media probe and silence-analysis result models."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AudioModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AudioStream(AudioModel):
    stream_index: int = Field(ge=0)
    codec: str | None = None
    sample_rate: int | None = Field(default=None, gt=0)
    channels: int | None = Field(default=None, gt=0)
    duration_us: int | None = Field(default=None, gt=0)
    start_time_us: int | None = None


class VideoStream(AudioModel):
    stream_index: int = Field(ge=0)
    codec: str | None = None
    width: int | None = Field(default=None, gt=0)
    height: int | None = Field(default=None, gt=0)
    frame_rate: Decimal | None = None
    real_frame_rate: Decimal | None = None
    average_frame_rate: Decimal | None = None
    frame_count: int | None = Field(default=None, gt=0)
    constant_frame_timing: bool | None = None
    timebase: str | None = None
    duration_us: int | None = Field(default=None, gt=0)
    start_time_us: int | None = None


class MediaProbeResult(AudioModel):
    media_path: Path
    duration_us: int | None = Field(default=None, ge=0)
    container_start_time_us: int | None = None
    timestamp_origin_us: int | None = None
    video_streams: list[VideoStream] = Field(default_factory=list)
    audio_streams: list[AudioStream] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SilenceDetectionConfig(AudioModel):
    profile: Literal["conservative", "balanced", "dynamic"] = "balanced"
    threshold_db: Decimal = Field(ge=-100, le=0)
    min_silence_us: int = Field(gt=0, le=3_600_000_000)
    padding_before_us: int = Field(ge=0, le=600_000_000)
    padding_after_us: int = Field(ge=0, le=600_000_000)

    @model_validator(mode="after")
    def finite_threshold(self) -> SilenceDetectionConfig:
        if not self.threshold_db.is_finite():
            raise ValueError("threshold_db must be finite")
        return self


class SilenceInterval(AudioModel):
    start_us: int = Field(ge=0)
    end_us: int = Field(gt=0)
    duration_us: int = Field(gt=0)

    @model_validator(mode="after")
    def consistent_duration(self) -> SilenceInterval:
        if self.end_us <= self.start_us:
            raise ValueError("end_us must be greater than start_us")
        if self.duration_us != self.end_us - self.start_us:
            raise ValueError("duration_us must equal end_us - start_us")
        return self


class TimelineSilenceInterval(AudioModel):
    asset_id: str
    segment_id: str
    source_start_us: int = Field(ge=0)
    source_end_us: int = Field(gt=0)
    timeline_start_us: int = Field(ge=0)
    timeline_end_us: int = Field(gt=0)
    duration_us: int = Field(gt=0)

    @model_validator(mode="after")
    def consistent_ranges(self) -> TimelineSilenceInterval:
        if self.source_end_us <= self.source_start_us:
            raise ValueError("source_end_us must be greater than source_start_us")
        if self.timeline_end_us <= self.timeline_start_us:
            raise ValueError("timeline_end_us must be greater than timeline_start_us")
        if self.duration_us != self.source_end_us - self.source_start_us:
            raise ValueError("duration_us must match the source intersection")
        if self.duration_us != self.timeline_end_us - self.timeline_start_us:
            raise ValueError("timeline duration must match the source intersection at 1x")
        return self


class SilenceAnalysisResult(AudioModel):
    schema_version: str = "1.0"
    status: Literal["success"] = "success"
    operation_id: UUID
    operation: Literal["analyze_silence"] = "analyze_silence"
    profile: str
    effective_configuration: SilenceDetectionConfig
    media: MediaProbeResult
    audio_stream: AudioStream
    detected_silences: list[SilenceInterval] = Field(default_factory=list)
    total_silence_us: int = Field(ge=0)
    warnings: list[str] = Field(default_factory=list)
    project_id: str | None = None
    project_name: str | None = None
    project_fingerprint: str | None = None
    timeline_duration_us: int | None = Field(default=None, ge=0)
    timeline_silences: list[TimelineSilenceInterval] = Field(default_factory=list)
    total_timeline_silence_us: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def total_matches(self) -> SilenceAnalysisResult:
        if self.total_silence_us != sum(item.duration_us for item in self.detected_silences):
            raise ValueError("total_silence_us must equal the sum of detected intervals")
        if self.total_timeline_silence_us is not None:
            mapped_total = sum(item.duration_us for item in self.timeline_silences)
            if self.total_timeline_silence_us != mapped_total:
                raise ValueError("total_timeline_silence_us must equal mapped intervals")
        return self
