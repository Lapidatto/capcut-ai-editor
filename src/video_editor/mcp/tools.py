"""Typed MCP tools delegating to the existing application use cases."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Callable, Literal
from uuid import UUID, uuid4

from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, model_validator

from video_editor.application.analyze_silence import analyze_project_silence
from video_editor.application.apply_edit import apply_cut_plan
from video_editor.application.error_reporting import operation_error_payload
from video_editor.application.inspect_project import (
    get_project_capabilities,
    inspect_project as inspect_project_use_case,
)
from video_editor.application.list_projects import list_projects as list_projects_use_case
from video_editor.application.plan_edit import plan_explicit_cuts_from_snapshot
from video_editor.application.remove_silence import remove_silence as remove_silence_use_case
from video_editor.audio.silence_detector import build_detection_config
from video_editor.core.config import Settings
from video_editor.core.contracts import ProjectReader
from video_editor.core.errors import VideoEditorError
from video_editor.core.models.editing import RemoveInterval
from video_editor.core.models.project import ProjectReference, ProjectSelector
from video_editor.editing.intervals import seconds_to_microseconds
from video_editor.integrations.capcut.writer import CapCutProjectWriter

logger = logging.getLogger(__name__)


class IntervalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_seconds: Decimal = Field(ge=0, description="Start in original timeline seconds.")
    end_seconds: Decimal = Field(gt=0, description="End in original timeline seconds.")

    @model_validator(mode="after")
    def validate_interval(self) -> IntervalRequest:
        if not self.start_seconds.is_finite() or not self.end_seconds.is_finite():
            raise ValueError("Interval coordinates must be finite seconds values.")
        if self.end_seconds <= self.start_seconds:
            raise ValueError("Each interval end must be greater than its start.")
        return self


@dataclass
class ToolStage:
    name: str


@dataclass(frozen=True)
class Runtime:
    settings: Settings
    reader: ProjectReader
    writer: CapCutProjectWriter


def _selector(
    project_name: str | None,
    project_id: str | None,
    project_path: Path | None,
) -> ProjectSelector:
    return ProjectSelector(
        project_name=project_name,
        project_id=project_id,
        project_path=project_path,
    )


def _project_summary(project: ProjectReference) -> dict[str, Any]:
    return {
        "project_id": project.project_id,
        "project_name": project.project_name,
        "project_path": str(project.project_path),
        "duration_us": project.duration_us,
        "discovery_status": project.discovery_status,
    }


def _error_result(payload: dict[str, object]) -> CallToolResult:
    text = f"{payload['error_code']}: {payload['message']}"
    return CallToolResult(
        content=[TextContent(type="text", text=text)],
        structured_content=payload,
        is_error=True,
    )


def _dispatch(
    operation: str,
    handler: Callable[[UUID, ToolStage], dict[str, Any]],
    *,
    operation_id: UUID | None = None,
) -> dict[str, Any] | CallToolResult:
    identifier = operation_id or uuid4()
    tracker = ToolStage("PREFLIGHT")
    started = time.perf_counter()
    logger.info(
        "operation_id=%s interface=mcp tool=%s stage=%s status=started",
        identifier,
        operation,
        tracker.name,
    )
    try:
        result = handler(identifier, tracker)
    except Exception as exc:
        stage = (
            getattr(exc, "silence_removal_stage", None)
            or getattr(exc, "mcp_stage", None)
            or tracker.name
        )
        if not hasattr(exc, "silence_removal_operation_id"):
            setattr(exc, "silence_removal_operation_id", str(identifier))
        payload = operation_error_payload(
            exc,
            operation,
            stage=stage,
            operation_id=str(identifier),
        )
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        logger.error(
            "operation_id=%s interface=mcp tool=%s stage=%s status=%s error_code=%s "
            "error_type=%s project_changed=%s recovered=%s recovery_available=%s "
            "duration_ms=%d detail=%s",
            identifier,
            operation,
            stage,
            payload["status"],
            payload["error_code"],
            type(exc).__name__,
            payload["project_changed"],
            payload["recovered"],
            payload["recovery_available"],
            elapsed_ms,
            str(exc),
        )
        if not isinstance(exc, VideoEditorError):
            logger.exception("operation_id=%s unexpected_mcp_failure", identifier)
        return _error_result(payload)
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    logger.info(
        "operation_id=%s interface=mcp tool=%s stage=%s status=%s duration_ms=%d",
        identifier,
        operation,
        tracker.name,
        result.get("status", "SUCCESS"),
        elapsed_ms,
    )
    result.setdefault("operation_id", str(identifier))
    result.setdefault("duration_ms", elapsed_ms)
    return result


def register_tools(
    server: MCPServer,
    settings: Settings,
    reader: ProjectReader,
    writer: CapCutProjectWriter,
) -> None:
    runtime = Runtime(settings, reader, writer)
    read_only = ToolAnnotations(read_only_hint=True, open_world_hint=False)
    editor = ToolAnnotations(
        read_only_hint=False,
        destructive_hint=True,
        idempotent_hint=False,
        open_world_hint=False,
    )

    @server.tool(annotations=read_only)
    def list_projects() -> dict[str, Any]:
        """List local CapCut projects without opening or analyzing their media."""

        def run(operation_id: UUID, stage: ToolStage) -> dict[str, Any]:
            stage.name = "PROJECT_DISCOVERY"
            projects = list_projects_use_case(runtime.reader)
            return {"status": "SUCCESS", "projects": [_project_summary(item) for item in projects]}

        result = _dispatch("list_projects", run)
        return result if isinstance(result, CallToolResult) else result

    @server.tool(annotations=read_only)
    def inspect_project(
        project_name: Annotated[str | None, Field(description="Exact project name selector.")] = None,
        project_id: Annotated[str | None, Field(description="Unique CapCut project ID selector.")] = None,
        project_path: Annotated[Path | None, Field(description="Authorized path inside the configured CapCut drafts root.")] = None,
    ) -> dict[str, Any]:
        """Summarize one supported project; supply exactly one project selector."""

        def run(operation_id: UUID, stage: ToolStage) -> dict[str, Any]:
            stage.name = "PROJECT_SELECTION"
            selector = _selector(project_name, project_id, project_path)
            stage.name = "PROJECT_INSPECTION"
            snapshot = inspect_project_use_case(runtime.reader, selector)
            compatibility = snapshot.compatibility
            return {
                "status": "SUCCESS",
                "project": _project_summary(snapshot.project_reference),
                "timeline": {
                    "duration_us": snapshot.timeline.duration_us,
                    "frame_rate": str(snapshot.timeline.frame_rate) if snapshot.timeline.frame_rate is not None else None,
                    "track_count": len(snapshot.timeline.tracks),
                    "segment_count": snapshot.timeline.segment_count,
                },
                "media": [
                    {
                        "asset_id": item.asset_id,
                        "media_type": item.media_type,
                        "file_path": str(item.file_path) if item.file_path else None,
                        "exists": item.exists,
                        "duration_us": item.duration_us,
                    }
                    for item in snapshot.media_assets
                ],
                "compatibility": {
                    "schema_status": compatibility.schema_status,
                    "production_write_status": compatibility.production_write_status,
                    "silence_profile_status": compatibility.preliminary_silence_profile_status,
                    "detected_features": [
                        {"feature": item.feature, "status": item.status}
                        for item in compatibility.detected_features
                    ],
                },
                "restrictions": list(compatibility.blocking_reasons),
                "warnings": list(dict.fromkeys([*snapshot.warnings, *compatibility.warnings])),
            }

        result = _dispatch("inspect_project", run)
        return result if isinstance(result, CallToolResult) else result

    @server.tool(annotations=read_only)
    def get_capabilities(
        project_name: Annotated[str | None, Field(description="Optional exact project name.")] = None,
        project_id: Annotated[str | None, Field(description="Optional unique project ID.")] = None,
        project_path: Annotated[Path | None, Field(description="Optional authorized project path.")] = None,
    ) -> dict[str, Any]:
        """Report implemented, blocked, and unverified engine capabilities."""

        def run(operation_id: UUID, stage: ToolStage) -> dict[str, Any]:
            selectors = (project_name, project_id, project_path)
            if any(value is not None for value in selectors):
                stage.name = "PROJECT_SELECTION"
                selector = _selector(project_name, project_id, project_path)
            else:
                selector = None
            stage.name = "CAPABILITY_REPORT"
            report = get_project_capabilities(runtime.reader, selector)
            return report.model_dump(mode="json")

        result = _dispatch("get_capabilities", run)
        return result if isinstance(result, CallToolResult) else result

    @server.tool(annotations=read_only)
    def analyze_silence(
        project_name: Annotated[str | None, Field(description="Exact project name selector.")] = None,
        project_id: Annotated[str | None, Field(description="Unique project ID selector.")] = None,
        project_path: Annotated[Path | None, Field(description="Authorized project path.")] = None,
        profile: Literal["conservative", "balanced", "dynamic"] = "balanced",
        threshold_db: Annotated[Decimal | None, Field(description="Optional threshold in dBFS.")] = None,
        min_silence_seconds: Annotated[Decimal | None, Field(gt=0, description="Optional minimum silence duration in seconds.")] = None,
        audio_stream_index: Annotated[int | None, Field(ge=0, description="Optional audio stream index.")] = None,
        timeout_seconds: Annotated[float, Field(gt=0, le=3600, description="Media analysis timeout in seconds.")] = 3600,
        include_intervals: bool = False,
    ) -> dict[str, Any]:
        """Analyze mapped silence only; this read-only tool never plans or edits cuts."""

        operation_id = uuid4()

        def run(identifier: UUID, stage: ToolStage) -> dict[str, Any]:
            stage.name = "PROJECT_SELECTION"
            selector = _selector(project_name, project_id, project_path)
            configuration = build_detection_config(
                profile,
                threshold_db=threshold_db,
                min_silence_us=(
                    seconds_to_microseconds(min_silence_seconds)
                    if min_silence_seconds is not None
                    else None
                ),
            )
            stage.name = "MEDIA_ANALYSIS"
            analysis = analyze_project_silence(
                runtime.reader,
                selector,
                ffmpeg_executable=runtime.settings.tools.ffmpeg.executable,
                ffprobe_executable=runtime.settings.tools.ffprobe.executable,
                timeout_seconds=timeout_seconds,
                audio_stream_index=audio_stream_index,
                configuration=configuration,
                operation_id=identifier,
            )
            payload: dict[str, Any] = {
                "status": "SUCCESS",
                "operation": "analyze_silence",
                "operation_id": str(analysis.operation_id),
                "project_id": analysis.project_id,
                "project_name": analysis.project_name,
                "profile": analysis.profile,
                "duration_us": analysis.timeline_duration_us,
                "detected_silence_count": len(analysis.detected_silences),
                "mapped_silence_count": len(analysis.timeline_silences),
                "total_detected_silence_us": analysis.total_silence_us,
                "total_mapped_silence_us": analysis.total_timeline_silence_us,
                "warnings": analysis.warnings,
            }
            if include_intervals:
                payload["detected_intervals"] = [
                    item.model_dump(mode="json") for item in analysis.detected_silences
                ]
                payload["mapped_intervals"] = [
                    item.model_dump(mode="json") for item in analysis.timeline_silences
                ]
            return payload

        result = _dispatch("analyze_silence", run, operation_id=operation_id)
        return result if isinstance(result, CallToolResult) else result

    @server.tool(annotations=editor)
    def remove_silence(
        project_name: Annotated[str | None, Field(description="Exact project name selector.")] = None,
        project_id: Annotated[str | None, Field(description="Unique project ID selector.")] = None,
        project_path: Annotated[Path | None, Field(description="Authorized project path.")] = None,
        profile: Literal["conservative", "balanced", "dynamic"] = "balanced",
        threshold_db: Annotated[Decimal | None, Field(description="Optional threshold in dBFS.")] = None,
        min_silence_seconds: Annotated[Decimal | None, Field(gt=0, description="Minimum silence duration in seconds.")] = None,
        padding_before_seconds: Annotated[Decimal | None, Field(ge=0, le=600, description="Preserved margin before the next speech, at the end of silence, in seconds.")] = None,
        padding_after_seconds: Annotated[Decimal | None, Field(ge=0, le=600, description="Preserved margin after the previous speech, at the start of silence, in seconds.")] = None,
        audio_stream_index: Annotated[int | None, Field(ge=0, description="Optional audio stream index.")] = None,
        max_removal_ratio: Annotated[Decimal, Field(ge=Decimal("0.1"), le=Decimal("0.7"))] = Decimal("0.7"),
        timeout_seconds: Annotated[float, Field(gt=0, le=3600)] = 3600,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Detect and remove silence; dry_run defaults true, set false only when editing is authorized."""

        operation_id = uuid4()

        def run(identifier: UUID, stage: ToolStage) -> dict[str, Any]:
            stage.name = "PROJECT_SELECTION"
            selector = _selector(project_name, project_id, project_path)
            stage.name = "SILENCE_CONFIGURATION"
            configuration = build_detection_config(
                profile,
                threshold_db=threshold_db,
                min_silence_us=(seconds_to_microseconds(min_silence_seconds) if min_silence_seconds is not None else None),
                padding_before_us=(seconds_to_microseconds(padding_before_seconds) if padding_before_seconds is not None else None),
                padding_after_us=(seconds_to_microseconds(padding_after_seconds) if padding_after_seconds is not None else None),
            )
            return remove_silence_use_case(
                runtime.reader,
                runtime.writer,
                runtime.settings,
                selector,
                configuration=configuration,
                timeout_seconds=timeout_seconds,
                audio_stream_index=audio_stream_index,
                max_removal_ratio=max_removal_ratio,
                dry_run=dry_run,
                operation_id=identifier,
            ).model_dump(mode="json")

        result = _dispatch("remove_silence", run, operation_id=operation_id)
        return result if isinstance(result, CallToolResult) else result

    @server.tool(annotations=editor)
    def remove_intervals(
        intervals: list[IntervalRequest],
        project_name: Annotated[str | None, Field(description="Exact project name selector.")] = None,
        project_id: Annotated[str | None, Field(description="Unique project ID selector.")] = None,
        project_path: Annotated[Path | None, Field(description="Authorized project path.")] = None,
        max_removal_ratio: Annotated[Decimal, Field(ge=Decimal("0.1"), le=Decimal("0.7"))] = Decimal("0.7"),
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Remove explicit original-timeline intervals; dry_run defaults true and never applies silence padding."""

        operation_id = uuid4()

        def run(identifier: UUID, stage: ToolStage) -> dict[str, Any]:
            if not intervals:
                raise ValueError("At least one timeline interval must be provided.")
            stage.name = "PROJECT_SELECTION"
            selector = _selector(project_name, project_id, project_path)
            stage.name = "PREFLIGHT"
            snapshot = runtime.writer.preflight(selector, dry_run=dry_run)
            stage.name = "CUT_PLANNING"
            remove = [
                RemoveInterval(
                    start_us=seconds_to_microseconds(item.start_seconds),
                    end_us=seconds_to_microseconds(item.end_seconds),
                    duration_us=(
                        seconds_to_microseconds(item.end_seconds)
                        - seconds_to_microseconds(item.start_seconds)
                    ),
                    reason="explicit",
                )
                for item in intervals
            ]
            plan = plan_explicit_cuts_from_snapshot(
                runtime.settings,
                snapshot,
                remove,
                max_removal_ratio=max_removal_ratio,
            )
            stage.name = "STRUCTURAL_VALIDATION" if dry_run else "APPLYING_EDIT"
            edited = apply_cut_plan(runtime.writer, plan, dry_run=dry_run)
            return {
                "status": edited.status,
                "operation": "remove_intervals",
                "operation_id": str(identifier),
                "writer_operation_id": str(edited.operation_id),
                "plan_id": str(plan.plan_id),
                "project_id": edited.project_id,
                "project_name": plan.project_name,
                "original_duration_us": edited.original_duration_us,
                "final_duration_us": edited.final_duration_us,
                "final_duration_is_estimate": edited.status == "DRY_RUN",
                "planned_cuts": len(plan.remove_intervals),
                "cuts_applied": edited.cuts_applied,
                "planned_removed_duration_us": plan.total_removed_us,
                "removed_duration_us": edited.removed_duration_us,
                "segments_before": edited.segments_before,
                "segments_after": edited.segments_after,
                "project_changed": edited.project_changed,
                "structural_validation": edited.structural_validation,
                "backup_id": edited.backup_id,
                "recovered": edited.recovered,
                "recovery_available": edited.recovery_available,
                "warnings": edited.warnings,
            }

        result = _dispatch("remove_intervals", run, operation_id=operation_id)
        return result if isinstance(result, CallToolResult) else result
