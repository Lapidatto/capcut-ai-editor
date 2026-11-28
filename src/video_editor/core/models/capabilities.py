"""Structured capability states for editor integrations."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CapabilityStatus = Literal[
    "AVAILABLE",
    "UNSUPPORTED",
    "NOT_VERIFIED",
    "NOT_IMPLEMENTED",
    "BLOCKED",
]


class CapabilityResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capability_name: str
    status: CapabilityStatus
    reason: str
    constraints: list[str] = Field(default_factory=list)


class CapabilityReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    editor: str
    project_id: str | None = None
    capabilities: list[CapabilityResult]
