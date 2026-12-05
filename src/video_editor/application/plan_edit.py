"""Application service for generic CapCut cut planning."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from video_editor.application.analyze_media import inspect_media
from video_editor.application.inspect_project import inspect_project
from video_editor.audio.ffprobe import has_constant_video_frame_timing
from video_editor.core.config import Settings
from video_editor.core.contracts import ProjectReader
from video_editor.core.errors import InvalidCutPlanError, ProjectAccessError
from video_editor.core.models.audio import MediaProbeResult, SilenceAnalysisResult
from video_editor.core.models.editing import CutPlan, RemoveInterval
from video_editor.core.models.project import ProjectSelector, ProjectSnapshot
from video_editor.editing.cut_planner import (
    create_cut_plan,
    media_identity,
    plan_silence_intervals,
)

MAX_ANALYSIS_JSON_BYTES = 8 * 1024 * 1024


def _probe_for_edit(path: Path, executable: str) -> MediaProbeResult:
    probe = inspect_media(path, ffprobe_executable=executable)
    if probe.video_streams:
        stream = probe.video_streams[0]
        constant = has_constant_video_frame_timing(
            path,
            expected_frame_rate=stream.average_frame_rate,
            timebase=stream.timebase,
            executable=executable,
        )
        probe.video_streams[0].constant_frame_timing = constant
    return probe


def _media_path(snapshot: ProjectSnapshot) -> Path:
    assets = [asset for asset in snapshot.media_assets if asset.media_type == "video"]
    if len(assets) != 1 or assets[0].file_path is None or assets[0].exists is not True:
        raise InvalidCutPlanError("Cut planning requires one existing local video media asset.")
    return assets[0].file_path


def _build_plan(
    reader: ProjectReader,
    settings: Settings,
    selector: ProjectSelector,
    intervals: list[RemoveInterval],
    *,
    max_removal_ratio: Decimal,
    warnings: list[str] | None = None,
    profile: str | None = None,
    effective_configuration: dict[str, str | int | float] | None = None,
    analysis_operation_id: UUID | None = None,
) -> CutPlan:
    snapshot = inspect_project(reader, selector)
    return plan_explicit_cuts_from_snapshot(
        settings,
        snapshot,
        intervals,
        max_removal_ratio=max_removal_ratio,
        warnings=warnings,
        profile=profile,
        effective_configuration=effective_configuration,
        analysis_operation_id=analysis_operation_id,
    )


def plan_explicit_cuts_from_snapshot(
    settings: Settings,
    snapshot: ProjectSnapshot,
    intervals: list[RemoveInterval],
    *,
    max_removal_ratio: Decimal = Decimal("0.7"),
    warnings: list[str] | None = None,
    profile: str | None = None,
    effective_configuration: dict[str, str | int | float] | None = None,
    analysis_operation_id: UUID | None = None,
) -> CutPlan:
    """Build an explicit timeline plan from an already inspected snapshot."""
    path = _media_path(snapshot)
    probe = _probe_for_edit(path, settings.tools.ffprobe.executable)
    return create_cut_plan(
        snapshot,
        intervals,
        probe,
        media_identity(path),
        max_removal_ratio=max_removal_ratio,
        warnings=warnings,
        profile=profile,
        effective_configuration=effective_configuration,
        analysis_operation_id=analysis_operation_id,
    )


def plan_explicit_cuts(
    reader: ProjectReader,
    settings: Settings,
    selector: ProjectSelector,
    intervals: list[RemoveInterval],
    *,
    max_removal_ratio: Decimal = Decimal("0.7"),
) -> CutPlan:
    """Plan explicit intervals without knowing why the caller selected them."""
    return _build_plan(reader, settings, selector, intervals, max_removal_ratio=max_removal_ratio)


def plan_cuts_from_analysis(
    reader: ProjectReader,
    settings: Settings,
    selector: ProjectSelector,
    analysis_path: Path,
    *,
    max_removal_ratio: Decimal = Decimal("0.7"),
    padding_before_us: int | None = None,
    padding_after_us: int | None = None,
) -> CutPlan:
    """Validate TASK-003 analysis identity and apply its configured margins."""
    try:
        with analysis_path.open("rb") as stream:
            payload = stream.read(MAX_ANALYSIS_JSON_BYTES + 1)
        if len(payload) > MAX_ANALYSIS_JSON_BYTES:
            raise InvalidCutPlanError("Silence analysis JSON exceeds the supported size limit.")
        analysis = SilenceAnalysisResult.model_validate_json(payload)
    except FileNotFoundError as exc:
        raise ProjectAccessError("The silence analysis file was not found.") from exc
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise InvalidCutPlanError("The silence analysis JSON is invalid.") from exc
    snapshot = inspect_project(reader, selector)
    intervals, warnings = plan_silence_intervals(
        snapshot,
        analysis,
        padding_before_us=padding_before_us,
        padding_after_us=padding_after_us,
    )
    config = analysis.effective_configuration
    effective: dict[str, str | int | float] = {
        "threshold_db": str(config.threshold_db),
        "min_silence_us": config.min_silence_us,
        "padding_before_us": config.padding_before_us
        if padding_before_us is None
        else padding_before_us,
        "padding_after_us": config.padding_after_us
        if padding_after_us is None
        else padding_after_us,
    }
    path = _media_path(snapshot)
    probe = _probe_for_edit(path, settings.tools.ffprobe.executable)
    return create_cut_plan(
        snapshot,
        intervals,
        probe,
        media_identity(path),
        max_removal_ratio=max_removal_ratio,
        warnings=warnings,
        profile=analysis.profile,
        effective_configuration=effective,
        analysis_operation_id=analysis.operation_id,
    )
