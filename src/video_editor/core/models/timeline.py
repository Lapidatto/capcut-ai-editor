"""Editor-independent timeline models with microsecond coordinates."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TimelineSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    segment_id: str
    track_id: str
    asset_id: str | None = None
    source_start_us: int = Field(ge=0)
    source_duration_us: int = Field(gt=0)
    timeline_start_us: int = Field(ge=0)
    timeline_duration_us: int = Field(gt=0)
    playback_speed: Decimal | None = None
    segment_type: str = "media"
    warnings: list[str] = Field(default_factory=list)


class TimelineTrack(BaseModel):
    model_config = ConfigDict(extra="forbid")

    track_id: str
    track_type: str
    segment_count: int = Field(ge=0)
    segments: list[TimelineSegment] = Field(default_factory=list)
    source_type: str | None = None

    @model_validator(mode="after")
    def segment_count_matches(self) -> TimelineTrack:
        if self.segment_count != len(self.segments):
            raise ValueError("segment_count must match the segments list")
        return self


class TimelineSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    duration_us: int | None = Field(default=None, ge=0)
    tracks: list[TimelineTrack] = Field(default_factory=list)
    segment_count: int = Field(ge=0)
    frame_rate: Decimal | None = None
    resolution: dict[str, int] | None = None
    warnings: list[str] = Field(default_factory=list)
    source_metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def segment_count_matches(self) -> TimelineSnapshot:
        actual = sum(track.segment_count for track in self.tracks)
        if self.segment_count != actual:
            raise ValueError("segment_count must match the segment totals across tracks")
        return self
