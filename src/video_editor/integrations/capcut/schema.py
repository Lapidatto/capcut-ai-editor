"""Recognition for the locally observed CapCut Desktop draft structure."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

CAPCUT_SCHEMA_ID = "capcut-desktop-draft-v1"


@dataclass(frozen=True)
class SchemaDetection:
    schema_id: str | None
    supported: bool
    reasons: tuple[str, ...]


def _is_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _valid_draft(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    tracks = value.get("tracks")
    materials = value.get("materials")
    return (
        isinstance(value.get("id"), str)
        and bool(value["id"].strip())
        and _is_integer(value.get("duration"))
        and isinstance(tracks, list)
        and isinstance(materials, dict)
    )


def detect_schema(
    metadata: dict[str, Any], root_draft: dict[str, Any], nested_draft: dict[str, Any]
) -> SchemaDetection:
    """Recognize only the structure evidenced by the CapCut 9.9.0 POC."""
    reasons: list[str] = []
    if not isinstance(metadata.get("draft_id"), str) or not metadata["draft_id"].strip():
        reasons.append("Project metadata does not contain a non-empty draft_id.")
    if not isinstance(metadata.get("draft_name"), str):
        reasons.append("Project metadata does not contain a draft_name string.")
    if not _valid_draft(root_draft):
        reasons.append("Root draft_content.json does not match the observed timeline structure.")
    if not _valid_draft(nested_draft):
        reasons.append("Nested timeline draft_content.json does not match the observed structure.")
    if reasons:
        return SchemaDetection(schema_id=None, supported=False, reasons=tuple(reasons))
    return SchemaDetection(
        schema_id=CAPCUT_SCHEMA_ID,
        supported=True,
        reasons=(
            "Recognized the observed draft_meta_info.json and mirrored "
            "root/nested draft_content.json structure.",
        ),
    )
