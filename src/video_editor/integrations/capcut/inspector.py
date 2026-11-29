"""Assembly of editor-neutral snapshots from CapCut read results."""

from __future__ import annotations

from video_editor.core.models.project import ProjectReference, ProjectSnapshot
from video_editor.integrations.capcut.compatibility import (
    capability_report,
    project_compatibility,
)
from video_editor.integrations.capcut.normalizer import NormalizationResult
from video_editor.integrations.capcut.schema import CAPCUT_SCHEMA_ID


def build_snapshot(
    reference: ProjectReference,
    normalized: NormalizationResult,
    fingerprint: str,
    editor_version: str | None,
) -> ProjectSnapshot:
    version_source = "user_configuration" if editor_version else "unknown"
    reference_with_duration = reference.model_copy(
        update={"duration_us": normalized.timeline.duration_us}
    )
    return ProjectSnapshot(
        schema_version="1.0",
        editor="CapCut Desktop",
        editor_version=editor_version,
        editor_version_source=version_source,
        project_reference=reference_with_duration,
        project_fingerprint=fingerprint,
        timeline=normalized.timeline,
        media_assets=list(normalized.media_assets),
        detected_features=list(normalized.features),
        compatibility=project_compatibility(normalized),
        available_capabilities=capability_report(reference, schema_supported=True),
        warnings=[
            f"Recognized CapCut schema: {CAPCUT_SCHEMA_ID}.",
            *normalized.warnings,
        ],
    )
