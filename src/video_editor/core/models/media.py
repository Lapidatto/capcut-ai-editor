"""Editor-independent media asset model."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class MediaAsset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asset_id: str
    media_type: str
    file_path: Path | None = None
    exists: bool | None = None
    duration_us: int | None = Field(default=None, ge=0)
    metadata_source: str = "editor_reported"
    source_metadata: dict[str, Any] = Field(default_factory=dict)
