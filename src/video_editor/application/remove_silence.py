"""Unified deterministic silence-removal workflow for a selected CapCut project."""

from __future__ import annotations

import logging
import time
from decimal import Decimal
from typing import Protocol
from uuid import UUID, uuid4

from video_editor.application.analyze_silence import analyze_project_snapshot_silence
from video_editor.audio.ffprobe import has_constant_video_frame_timing
from video_editor.audio.silence_detector import build_detection_config
from video_editor.audio.tools import resolve_executable
from video_editor.core.config import Settings
from video_editor.core.errors import (
    FFmpegUnavailableError,
    FFprobeUnavailableError,
    ProjectIncompatibleError,
)
from video_editor.core.contracts import ProjectReader
from video_editor.core.models.audio import MediaProbeResult, SilenceDetectionConfig
from video_editor.core.models.editing import CutPlan, EditOperationResult, SilenceRemovalResult
from video_editor.core.models.project import ProjectSelector, ProjectSnapshot
from video_editor.editing.cut_planner import create_cut_plan, media_identity, plan_silence_intervals

logger = logging.getLogger(__name__)


class SilenceWriter(Protocol):
    def preflight(
        self, selector: ProjectSelector, *, dry_run: bool = False
    ) -> ProjectSnapshot: ...

    def apply(
        self,
        plan: CutPlan,
        *,
        dry_run: bool = False,
        media_probe: MediaProbeResult | None = None,
    ) -> EditOperationResult: ...


def remove_silence(
    reader: ProjectReader,
    writer: SilenceWriter,
    settings: Settings,
    selector: ProjectSelector,
    *,
    configuration: SilenceDetectionConfig | None = None,
    timeout_seconds: float = 3600,
    audio_stream_index: int | None = None,
    max_removal_ratio: Decimal = Decimal("0.7"),
    dry_run: bool = False,
    operation_id: UUID | None = None,
) -> SilenceRemovalResult:
    """Detect, map, plan and optionally apply silence removal in one operation."""
    operation_id = operation_id or uuid4()
    total_started = time.perf_counter()
    durations: dict[str, int] = {}
    stage = "PREFLIGHT"

    def mark(name: str, started: float) -> None:
        durations[name] = round((time.perf_counter() - started) * 1000)

    try:
        if resolve_executable(settings.tools.ffmpeg.executable) is None:
            raise FFmpegUnavailableError("FFmpeg is not available at its configured location.")
        if resolve_executable(settings.tools.ffprobe.executable) is None:
            raise FFprobeUnavailableError("FFprobe is not available at its configured location.")
        selected_config = configuration or build_detection_config()
        stage = "PROJECT_INSPECTION"
        started = time.perf_counter()
        snapshot = writer.preflight(selector, dry_run=dry_run)
        mark(stage, started)
        stage = "MEDIA_ANALYSIS"
        started = time.perf_counter()
        assets = [item for item in snapshot.media_assets if item.media_type == "video"]
        if len(assets) != 1:
            raise ProjectIncompatibleError("The project must reference exactly one video asset.")
        asset = assets[0]
        if asset.file_path is None:
            raise ProjectIncompatibleError("The project has no local video asset.")
        identity_before = media_identity(asset.file_path)
        analysis_operation_id = uuid4()
        analysis = analyze_project_snapshot_silence(
            reader,
            snapshot,
            ffmpeg_executable=settings.tools.ffmpeg.executable,
            ffprobe_executable=settings.tools.ffprobe.executable,
            timeout_seconds=timeout_seconds,
            audio_stream_index=audio_stream_index,
            configuration=selected_config,
            operation_id=analysis_operation_id,
        )
        if media_identity(asset.file_path) != identity_before:
            from video_editor.core.errors import MediaStateChangedError

            raise MediaStateChangedError("The source media changed during silence analysis.")
        mark(stage, started)
        no_change_reason = None
        if not analysis.detected_silences:
            no_change_reason = "NO_SILENCE_DETECTED"
            intervals = []
            interval_warnings: list[str] = []
        else:
            stage = "TIMELINE_MAPPING"
            started = time.perf_counter()
            intervals, interval_warnings = plan_silence_intervals(snapshot, analysis)
            mark(stage, started)
            if not intervals:
                no_change_reason = "NO_REMOVABLE_INTERVAL"

        plan: CutPlan | None = None
        if intervals:
            stage = "CUT_PLANNING"
            started = time.perf_counter()
            if not analysis.media.video_streams:
                raise ProjectIncompatibleError("FFprobe found no video stream in the timeline media.")
            stream = analysis.media.video_streams[0]
            stream.constant_frame_timing = has_constant_video_frame_timing(
                analysis.media.media_path,
                expected_frame_rate=stream.average_frame_rate,
                timebase=stream.timebase,
                executable=settings.tools.ffprobe.executable,
                timeout_seconds=min(timeout_seconds, 300),
            )
            plan = create_cut_plan(
                snapshot,
                intervals,
                analysis.media,
                identity_before,
                max_removal_ratio=max_removal_ratio,
                warnings=[*analysis.warnings, *interval_warnings],
                profile=selected_config.profile,
                effective_configuration=selected_config.model_dump(mode="json"),
                analysis_operation_id=analysis.operation_id,
            )
            mark(stage, started)
            if plan.status == "NO_CHANGES":
                no_change_reason = "NO_REMOVABLE_INTERVAL"

        edit_result = None
        if plan is not None and plan.status == "READY":
            stage = "PROJECT_WRITING" if not dry_run else "STRUCTURAL_VALIDATION"
            started = time.perf_counter()
            edit_result = writer.apply(plan, dry_run=dry_run, media_probe=analysis.media)
            mark(stage, started)

        final_duration = (
            edit_result.final_duration_us
            if edit_result
            else snapshot.timeline.duration_us or 0
        )
        result_status = (
            "DRY_RUN" if dry_run and edit_result else "SUCCESS" if edit_result else "NO_CHANGES"
        )
        result = SilenceRemovalResult(
            operation_id=operation_id,
            analysis_operation_id=analysis.operation_id,
            status=result_status,
            project_id=snapshot.project_reference.project_id or "",
            project_name=snapshot.project_reference.project_name or "",
            profile=selected_config.profile,
            original_duration_us=snapshot.timeline.duration_us or 0,
            final_duration_us=final_duration,
            final_duration_is_estimate=bool(edit_result and edit_result.status == "DRY_RUN"),
            detected_silences=len(analysis.detected_silences),
            mapped_silences=len(analysis.timeline_silences),
            planned_cuts=len(plan.remove_intervals) if plan else 0,
            cuts_applied=edit_result.cuts_applied if edit_result else 0,
            planned_removed_duration_us=(
                edit_result.planned_removed_duration_us
                if edit_result
                else plan.total_removed_us if plan else 0
            ),
            removed_duration_us=edit_result.removed_duration_us if edit_result else 0,
            segments_before=(
                edit_result.segments_before
                if edit_result
                else len(snapshot.timeline.tracks[0].segments)
            ),
            segments_after=(
                edit_result.segments_after
                if edit_result
                else len(snapshot.timeline.tracks[0].segments)
            ),
            backup_id=edit_result.backup_id if edit_result else None,
            structural_validation=(
                "PASSED"
                if edit_result and edit_result.structural_validation == "PASSED"
                else "NOT_PERFORMED"
            ),
            project_changed=bool(edit_result and edit_result.project_changed),
            recovered=bool(edit_result and edit_result.recovered),
            recovery_available=bool(edit_result and edit_result.recovery_available),
            no_changes_reason=no_change_reason,
            stage_durations_ms=durations,
            total_duration_ms=round((time.perf_counter() - total_started) * 1000),
            warnings=list(
                dict.fromkeys(
                    [*analysis.warnings, *interval_warnings, *(plan.warnings if plan else [])]
                )
            ),
        )
        logger.info(
            "operation_id=%s operation=remove_silence project_id=%s profile=%s status=%s "
            "stage_durations_ms=%s total_duration_ms=%d",
            operation_id, result.project_id, result.profile, result.status,
            durations, result.total_duration_ms,
        )
        return result
    except Exception as exc:
        logger.exception(
            "operation_id=%s operation=remove_silence stage=%s status=failed error_type=%s",
            operation_id, stage, type(exc).__name__,
        )
        setattr(exc, "silence_removal_stage", stage)
        setattr(exc, "silence_removal_operation_id", str(operation_id))
        raise
