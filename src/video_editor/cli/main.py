"""Typer entry point for the video-editor command."""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Annotated, NoReturn
from uuid import uuid4

import typer
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from video_editor import __version__
from video_editor.application.analyze_media import inspect_media
from video_editor.application.analyze_silence import analyze_media_silence, analyze_project_silence
from video_editor.application.apply_edit import apply_cut_plan
from video_editor.application.doctor import DiagnosticReport, run_doctor
from video_editor.application.inspect_project import (
    get_project_capabilities,
    read_project_snapshot,
)
from video_editor.application.inspect_project import (
    inspect_project as inspect_project_use_case,
)
from video_editor.application.list_projects import list_projects
from video_editor.application.plan_edit import plan_cuts_from_analysis, plan_explicit_cuts
from video_editor.application.remove_silence import remove_silence as remove_silence_use_case
from video_editor.audio.silence_detector import build_detection_config
from video_editor.core import config as config_module
from video_editor.core.config import SettingsOverrides, load_settings
from video_editor.core.errors import (
    AmbiguousAudioStreamError,
    AmbiguousProjectError,
    AudioAnalysisTimeoutError,
    BackupError,
    CapCutProjectOpenError,
    CapCutStateUnknownError,
    ConfigurationError,
    EmptyTimelineNotAllowedError,
    FFmpegExecutionError,
    FFmpegUnavailableError,
    FFprobeExecutionError,
    FFprobeUnavailableError,
    InvalidAudioStreamError,
    InvalidCutIntervalError,
    InvalidCutPlanError,
    InvalidMediaError,
    InvalidProjectReferenceError,
    InvalidSilenceProfileError,
    InvalidTemporalRangeError,
    MediaAudioNotFoundError,
    MediaNotFoundError,
    MediaStateChangedError,
    ProjectAccessError,
    ProjectEditInProgressError,
    ProjectIncompatibleError,
    ProjectIntegrityError,
    ProjectNotFoundError,
    ProjectStateChangedError,
    ProjectValidationError,
    ProjectWriteError,
    RecoveryRequiredError,
    RemovalLimitExceededError,
    UnsupportedAudioTimestampError,
    UnsupportedPlaybackSpeedError,
    UnsupportedSchemaError,
    VideoEditorError,
)
from video_editor.core.models.editing import CutPlan
from video_editor.core.models.project import ProjectReference, ProjectSelector, ProjectSnapshot
from video_editor.editing.intervals import parse_remove_interval, seconds_to_microseconds
from video_editor.integrations.capcut.reader import CapCutProjectReader
from video_editor.integrations.capcut.writer import CapCutProjectWriter
from video_editor.services.logging import configure_logging

app = typer.Typer(help="Local video editing automation engine.", no_args_is_help=True)
stderr_console = Console(stderr=True)


@app.command()
def version() -> None:
    """Show the installed package version."""
    typer.echo(__version__)


def _render_report(report: DiagnosticReport) -> None:
    table = Table(title=f"AI Video Editor environment — {report.overall_status}")
    table.add_column("Check")
    table.add_column("Status")
    table.add_column("Details")
    for name, result in report.checks.items():
        detail = result.message
        if result.path:
            detail = f"{detail} ({result.path})"
        table.add_row(name, result.status, detail)
    Console().print(table)

    readiness = Table(title="Readiness")
    readiness.add_column("Capability")
    readiness.add_column("Ready")
    readiness.add_column("Reason")
    for name, ready in report.readiness.model_dump().items():
        if name == "reasons":
            continue
        reason = "; ".join(report.readiness.reasons[name]) or "All checked prerequisites passed."
        readiness.add_row(name.removesuffix("_ready"), "yes" if ready else "no", reason)
    Console().print(readiness)
    Console().print(
        f"CapCut {report.capcut.version_value or 'version unknown'}; "
        f"compatibility {report.capcut.compatibility}; "
        f"operation {report.operation_id}"
    )


@app.command()
def doctor(
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    workspace: Annotated[
        Path | None, typer.Option(help="Override the workspace directory.")
    ] = None,
    ffmpeg: Annotated[str | None, typer.Option(help="Override the FFmpeg executable.")] = None,
    ffprobe: Annotated[str | None, typer.Option(help="Override the FFprobe executable.")] = None,
    capcut_projects_dir: Annotated[
        Path | None,
        typer.Option("--capcut-projects-dir", help="Override CapCut projects directory."),
    ] = None,
    capcut_version: Annotated[
        str | None, typer.Option(help="Supply the CapCut app version shown by the editor.")
    ] = None,
    execution_mode: Annotated[
        str | None, typer.Option(help="CapCut mode: auto, offline, or live.")
    ] = None,
    log_level: Annotated[
        str | None, typer.Option(help="Logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL.")
    ] = None,
) -> None:
    """Inspect local tools, workspace, and CapCut without modifying project files."""
    operation_id = str(uuid4())
    try:
        overrides = SettingsOverrides(
            workspace=workspace,
            ffmpeg=ffmpeg,
            ffprobe=ffprobe,
            capcut_projects_directory=capcut_projects_dir,
            capcut_version=capcut_version,
            execution_mode=execution_mode.lower() if execution_mode else None,
            log_level=log_level.upper() if log_level else None,
        )
        settings = load_settings(config_path, overrides)
    except VideoEditorError as exc:
        stderr_console.print(f"[red]Configuration error:[/red] {exc}")
        raise typer.Exit(code=2) from exc
    except Exception:
        stderr_console.print("[red]Configuration error:[/red] Unexpected configuration failure.")
        raise typer.Exit(code=2) from None

    logging_setup = configure_logging(settings.logging.level, settings.logging.directory)
    logger = logging.getLogger("video_editor.cli")
    logger.info("operation_id=%s command=doctor status=started", operation_id)
    if not logging_setup.file_available:
        logger.warning(
            "operation_id=%s command=doctor file_logging=unavailable error_type=%s",
            operation_id,
            logging_setup.error,
        )
    try:
        local_config_path = config_module.machine_local_config_path()
        config_source = "custom" if config_path is not None else "default"
        if local_config_path.is_file():
            config_source += "+local"
        report = run_doctor(
            settings=settings,
            operation_id=operation_id,
            logging_file_available=logging_setup.file_available,
            config_source=config_source,
        )
    except Exception:
        logger.exception("operation_id=%s command=doctor status=failed", operation_id)
        stderr_console.print(
            f"[red]Unexpected diagnostic failure.[/red] operation_id={operation_id}"
        )
        raise typer.Exit(code=1) from None

    logger.info(
        "operation_id=%s command=doctor status=completed overall_status=%s",
        operation_id,
        report.overall_status,
    )
    if json_output:
        typer.echo(report.model_dump_json(indent=2))
    else:
        _render_report(report)


def _project_reader(
    config_path: Path | None,
    capcut_projects_dir: Path | None,
    command_name: str,
) -> CapCutProjectReader:
    settings = load_settings(
        config_path,
        SettingsOverrides(capcut_projects_directory=capcut_projects_dir),
    )
    if not settings.integrations.capcut.enabled:
        raise VideoEditorError("CapCut integration is disabled in the active configuration.")
    logging_setup = configure_logging(settings.logging.level, settings.logging.directory)
    logger = logging.getLogger("video_editor.cli")
    logger.info(
        "operation_id=%s command=%s status=started",
        str(uuid4()),
        command_name,
    )
    if not logging_setup.file_available:
        logger.warning(
            "command=%s file_logging=unavailable error_type=%s",
            command_name,
            logging_setup.error,
        )
    return CapCutProjectReader(settings)


def _emit_project_error(exc: Exception, json_output: bool) -> NoReturn:
    error_map: dict[type[Exception], tuple[str, str]] = {
        ConfigurationError: (
            "CONFIGURATION_INVALID",
            "The active application configuration is invalid.",
        ),
        ProjectNotFoundError: (
            "PROJECT_NOT_FOUND",
            "The requested CapCut project was not found.",
        ),
        AmbiguousProjectError: (
            "PROJECT_AMBIGUOUS",
            "More than one project matches; select it using its unique ID or path.",
        ),
        ProjectAccessError: (
            "PROJECT_ACCESS_DENIED",
            "Project files could not be read safely.",
        ),
        UnsupportedSchemaError: (
            "PROJECT_SCHEMA_UNSUPPORTED",
            "This CapCut project format is not supported by the reader.",
        ),
        ProjectIntegrityError: (
            "PROJECT_STATE_INCONSISTENT",
            "Project metadata and timeline files are inconsistent.",
        ),
        InvalidProjectReferenceError: (
            "INVALID_PROJECT_REFERENCE",
            "The project path is invalid or outside the configured project directory.",
        ),
        ValueError: (
            "INVALID_PROJECT_REFERENCE",
            "Select exactly one project using its name, ID, or authorized path.",
        ),
    }
    operation_id = str(uuid4())
    error_code, message = (
        "PROJECT_OPERATION_FAILED",
        "The project operation could not be completed.",
    )
    for error_type, error_details in error_map.items():
        if isinstance(exc, error_type):
            error_code, message = error_details
            break
    logging.getLogger("video_editor.cli").error(
        "operation_id=%s status=failed error_code=%s error_type=%s detail=%s",
        operation_id,
        error_code,
        type(exc).__name__,
        str(exc),
    )
    if json_output:
        typer.echo(
            json.dumps(
                {
                    "status": "error",
                    "error_code": error_code,
                    "message": message,
                    "operation_id": operation_id,
                },
                ensure_ascii=False,
            )
        )
    else:
        stderr_console.print(f"[red]{error_code}:[/red] {message} operation_id={operation_id}")
    raise typer.Exit(code=2) from exc


def _selector(
    project: str | None,
    project_id: str | None,
    project_path: Path | None,
) -> ProjectSelector:
    return ProjectSelector(
        project_name=project,
        project_id=project_id,
        project_path=project_path,
    )


def _render_projects(projects: Sequence[ProjectReference]) -> None:
    table = Table(title="CapCut projects")
    for column in ("Name", "Project ID", "Duration (µs)", "Path", "Discovery", "Readable"):
        table.add_column(column)
    for project in projects:
        table.add_row(
            project.project_name or "(unnamed)",
            project.project_id or "—",
            str(project.duration_us) if project.duration_us is not None else "—",
            str(project.project_path),
            project.discovery_status,
            "yes" if project.discovery_status == "AVAILABLE" else "no",
        )
    Console().print(table)


def _audio_error(exc: Exception, json_output: bool) -> NoReturn:
    mapping: dict[type[Exception], tuple[str, str]] = {
        MediaNotFoundError: ("MEDIA_NOT_FOUND", "The media file could not be found."),
        InvalidMediaError: ("MEDIA_INVALID", "The media file could not be inspected."),
        MediaAudioNotFoundError: ("MEDIA_AUDIO_NOT_FOUND", "No usable audio stream was found."),
        AmbiguousAudioStreamError: ("AUDIO_STREAM_AMBIGUOUS", "Select an audio stream by index."),
        InvalidAudioStreamError: ("AUDIO_STREAM_INVALID", "The requested audio stream is invalid."),
        FFmpegUnavailableError: ("FFMPEG_NOT_AVAILABLE", "FFmpeg is unavailable."),
        FFprobeUnavailableError: ("FFPROBE_NOT_AVAILABLE", "FFprobe is unavailable."),
        FFmpegExecutionError: ("FFMPEG_EXECUTION_FAILED", "FFmpeg could not analyze this media."),
        FFprobeExecutionError: (
            "FFPROBE_EXECUTION_FAILED",
            "FFprobe could not inspect this media.",
        ),
        AudioAnalysisTimeoutError: (
            "AUDIO_ANALYSIS_TIMEOUT",
            "Audio analysis exceeded its timeout.",
        ),
        ProjectIncompatibleError: (
            "PROJECT_INCOMPATIBLE",
            "The project is outside supported analysis limits.",
        ),
        InvalidTemporalRangeError: (
            "INVALID_TEMPORAL_RANGE",
            "Media or timeline timing is inconsistent.",
        ),
        UnsupportedPlaybackSpeedError: (
            "UNSUPPORTED_PLAYBACK_SPEED",
            "Only verified 1x segments are supported.",
        ),
        UnsupportedAudioTimestampError: (
            "AUDIO_TIMESTAMP_UNSUPPORTED",
            "Audio timestamps cannot be mapped safely.",
        ),
        InvalidSilenceProfileError: (
            "INVALID_PROFILE",
            "The silence profile settings are invalid.",
        ),
        InvalidProjectReferenceError: (
            "PROJECT_SELECTOR_INVALID",
            "Select one valid CapCut project.",
        ),
        ValueError: ("INVALID_INPUT", "The provided analysis options are invalid."),
        ConfigurationError: ("CONFIGURATION_INVALID", "The active configuration is invalid."),
    }
    code, message = "AUDIO_ANALYSIS_FAILED", "Audio analysis could not be completed."
    for error_type, details in mapping.items():
        if isinstance(exc, error_type):
            code, message = details
            break
    operation_id = str(uuid4())
    logging.getLogger("video_editor.cli").error(
        "operation_id=%s status=failed error_code=%s error_type=%s detail=%s",
        operation_id,
        code,
        type(exc).__name__,
        str(exc),
    )
    payload = {
        "status": "error",
        "error_code": code,
        "message": message,
        "operation_id": operation_id,
    }
    if json_output:
        typer.echo(json.dumps(payload, ensure_ascii=False))
    else:
        stderr_console.print(f"[red]{code}:[/red] {message} operation_id={operation_id}")
    raise typer.Exit(code=2) from exc


def _seconds_to_microseconds(value: Decimal) -> int:
    return int((value * Decimal(1_000_000)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@app.command("probe-media")
def probe_media_command(
    media: Annotated[Path, typer.Option("--media", help="Local media file to inspect.")],
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    timeout: Annotated[float, typer.Option("--timeout", min=0.1, max=600)] = 60,
    ffprobe: Annotated[str | None, typer.Option("--ffprobe")] = None,
    config_path: Annotated[Path | None, typer.Option("--config")] = None,
) -> None:
    """Inspect local media metadata and streams without modifying the file."""
    try:
        settings = load_settings(config_path, SettingsOverrides(ffprobe=ffprobe))
        configure_logging(settings.logging.level, settings.logging.directory)
        result = inspect_media(
            media, ffprobe_executable=settings.tools.ffprobe.executable, timeout_seconds=timeout
        )
    except (VideoEditorError, ValueError) as exc:
        _audio_error(exc, json_output)
    typer.echo(result.model_dump_json(indent=2)) if json_output else Console().print_json(
        result.model_dump_json(indent=2)
    )


@app.command("analyze-silence")
def analyze_silence_command(
    media: Annotated[Path | None, typer.Option("--media")] = None,
    project: Annotated[str | None, typer.Option("--project")] = None,
    project_id: Annotated[str | None, typer.Option("--project-id")] = None,
    project_path: Annotated[Path | None, typer.Option("--project-path")] = None,
    profile: Annotated[str, typer.Option("--profile")] = "balanced",
    threshold: Annotated[Decimal | None, typer.Option("--threshold")] = None,
    min_silence: Annotated[Decimal | None, typer.Option("--min-silence")] = None,
    padding_before: Annotated[Decimal, typer.Option("--padding-before")] = Decimal(0),
    padding_after: Annotated[Decimal, typer.Option("--padding-after")] = Decimal(0),
    audio_stream_index: Annotated[int | None, typer.Option("--audio-stream-index")] = None,
    timeout: Annotated[float, typer.Option("--timeout", min=0.1, max=3600)] = 3600,
    ffmpeg: Annotated[str | None, typer.Option("--ffmpeg")] = None,
    ffprobe: Annotated[str | None, typer.Option("--ffprobe")] = None,
    json_output: Annotated[bool, typer.Option("--json")] = False,
    config_path: Annotated[Path | None, typer.Option("--config")] = None,
    capcut_projects_dir: Annotated[Path | None, typer.Option("--capcut-projects-dir")] = None,
) -> None:
    """Detect silence in local media or map it onto one supported CapCut project."""
    try:
        has_selector = any(value is not None for value in (project, project_id, project_path))
        if (media is None) == (not has_selector):
            raise ValueError("Provide exactly one media file or project selector.")
        settings = load_settings(
            config_path,
            SettingsOverrides(
                ffmpeg=ffmpeg, ffprobe=ffprobe, capcut_projects_directory=capcut_projects_dir
            ),
        )
        configure_logging(settings.logging.level, settings.logging.directory)
        config = build_detection_config(
            profile=profile,
            threshold_db=threshold,
            min_silence_us=(
                _seconds_to_microseconds(min_silence) if min_silence is not None else None
            ),
            padding_before_us=_seconds_to_microseconds(padding_before),
            padding_after_us=_seconds_to_microseconds(padding_after),
        )
        if media is not None:
            result = analyze_media_silence(
                media,
                ffmpeg_executable=settings.tools.ffmpeg.executable,
                ffprobe_executable=settings.tools.ffprobe.executable,
                timeout_seconds=timeout,
                audio_stream_index=audio_stream_index,
                configuration=config,
            )
        else:
            reader = _project_reader(config_path, capcut_projects_dir, "analyze-silence")
            result = analyze_project_silence(
                reader,
                _selector(project, project_id, project_path),
                ffmpeg_executable=settings.tools.ffmpeg.executable,
                ffprobe_executable=settings.tools.ffprobe.executable,
                timeout_seconds=timeout,
                audio_stream_index=audio_stream_index,
                configuration=config,
            )
    except (VideoEditorError, ValueError) as exc:
        _audio_error(exc, json_output)
    typer.echo(result.model_dump_json(indent=2)) if json_output else Console().print_json(
        result.model_dump_json(indent=2)
    )


def _edit_error(
    exc: Exception,
    json_output: bool,
    *,
    operation: str = "apply_cuts",
    stage: str | None = None,
) -> NoReturn:
    mapping: dict[type[Exception], tuple[str, str, str, bool, bool, bool]] = {
        InvalidCutIntervalError: (
            "INVALID_CUT_INTERVAL",
            "A removal interval is invalid.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        OSError: (
            "FILE_ACCESS_FAILED",
            "A local plan or project file could not be accessed.",
            "FAILED",
            False,
            False,
            False,
        ),
        InvalidCutPlanError: (
            "INVALID_CUT_PLAN",
            "The CutPlan is invalid or inconsistent.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        ProjectIncompatibleError: (
            "PROJECT_INCOMPATIBLE",
            "This project is outside the supported writing scope.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        ProjectEditInProgressError: (
            "PROJECT_EDIT_IN_PROGRESS",
            "Another edit or recovery operation is using this project.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        ProjectStateChangedError: (
            "PROJECT_STATE_CHANGED",
            "The project changed after planning.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        MediaStateChangedError: (
            "MEDIA_STATE_CHANGED",
            "The source media changed after planning.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        CapCutProjectOpenError: (
            "CAPCUT_PROJECT_OPEN",
            "Close CapCut before applying offline edits.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        CapCutStateUnknownError: (
            "CAPCUT_STATE_UNKNOWN",
            "CapCut process state could not be verified.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        RemovalLimitExceededError: (
            "REMOVAL_LIMIT_EXCEEDED",
            "The requested removal exceeds the configured limit.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        EmptyTimelineNotAllowedError: (
            "EMPTY_TIMELINE_NOT_ALLOWED",
            "The operation would remove all timeline content.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        BackupError: (
            "BACKUP_FAILED",
            "A verified backup could not be prepared; no edit was applied.",
            "FAILED",
            False,
            False,
            False,
        ),
        ProjectWriteError: (
            "PROJECT_WRITE_FAILED",
            "Writing failed; the original project state was restored.",
            "ROLLED_BACK",
            False,
            True,
            True,
        ),
        ProjectValidationError: (
            "PROJECT_VALIDATION_FAILED",
            "The written project failed structural validation.",
            "ROLLED_BACK",
            False,
            True,
            True,
        ),
        RecoveryRequiredError: (
            "RECOVERY_REQUIRED",
            "Recovery needs attention; the backup has been preserved.",
            "RECOVERY_REQUIRED",
            True,
            False,
            True,
        ),
        ConfigurationError: (
            "CONFIGURATION_INVALID",
            "The active configuration is invalid.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        InvalidProjectReferenceError: (
            "PROJECT_SELECTOR_INVALID",
            "Select one project inside the configured project root.",
            "BLOCKED",
            False,
            False,
            False,
        ),
        ValueError: (
            "INVALID_INPUT",
            "The provided edit options are invalid.",
            "BLOCKED",
            False,
            False,
            False,
        ),
    }
    code, message, status, changed, recovered, backup_available = (
        "EDIT_OPERATION_FAILED",
        "The edit operation could not be completed.",
        "FAILED",
        False,
        False,
        False,
    )
    for error_type, details in mapping.items():
        if isinstance(exc, error_type):
            code, message, status, changed, recovered, backup_available = details
            break
    operation_id = getattr(exc, "silence_removal_operation_id", str(uuid4()))
    logging.getLogger("video_editor.cli").error(
        "operation_id=%s operation=%s stage=%s status=%s error_code=%s error_type=%s detail=%s",
        operation_id,
        operation,
        stage or "UNKNOWN",
        status,
        code,
        type(exc).__name__,
        str(exc),
    )
    payload = {
        "status": status,
        "operation": operation,
        "operation_id": operation_id,
        "error_code": code,
        "message": message,
        "project_changed": changed,
        "recovered": recovered,
        "recovery_available": backup_available,
    }
    if stage is not None:
        payload["stage"] = stage
    if json_output:
        typer.echo(json.dumps(payload, ensure_ascii=False))
    else:
        stderr_console.print(f"[red]{code}:[/red] {message} operation_id={operation_id}")
    raise typer.Exit(code=2) from exc


@app.command("remove-silence")
def remove_silence_command(
    project: Annotated[str | None, typer.Option("--project", help="Select an exact project name.")] = None,
    project_id: Annotated[str | None, typer.Option("--project-id")] = None,
    project_path: Annotated[Path | None, typer.Option("--project-path")] = None,
    profile: Annotated[str, typer.Option("--profile", help="conservative, balanced, or dynamic.")] = "balanced",
    threshold: Annotated[Decimal | None, typer.Option("--threshold", help="Silence threshold in dBFS.")] = None,
    min_silence: Annotated[Decimal | None, typer.Option("--min-silence", help="Minimum silence duration in seconds.")] = None,
    padding_before: Annotated[Decimal | None, typer.Option("--padding-before", help="Keep this many seconds before detected silence.")] = None,
    padding_after: Annotated[Decimal | None, typer.Option("--padding-after", help="Keep this many seconds after detected silence.")] = None,
    audio_stream_index: Annotated[int | None, typer.Option("--audio-stream-index", min=0)] = None,
    max_removal_ratio: Annotated[Decimal, typer.Option("--max-removal-ratio", min=0.1, max=0.7)] = Decimal("0.7"),
    timeout: Annotated[float, typer.Option("--timeout", min=0.1, max=3600)] = 3600,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Validate and report without changing the project.")] = False,
    json_output: Annotated[bool, typer.Option("--json", help="Emit structured JSON.")] = False,
    config_path: Annotated[Path | None, typer.Option("--config")] = None,
    capcut_projects_dir: Annotated[Path | None, typer.Option("--capcut-projects-dir")] = None,
    ffmpeg: Annotated[str | None, typer.Option("--ffmpeg")] = None,
    ffprobe: Annotated[str | None, typer.Option("--ffprobe")] = None,
) -> None:
    """Detect silence, plan timeline removals, and apply them in one operation."""
    stage = "CONFIGURATION"
    try:
        selector = _selector(project, project_id, project_path)
        settings = load_settings(
            config_path,
            SettingsOverrides(
                ffmpeg=ffmpeg,
                ffprobe=ffprobe,
                capcut_projects_directory=capcut_projects_dir,
            ),
        )
        configure_logging(settings.logging.level, settings.logging.directory)
        config = build_detection_config(
            profile,
            threshold_db=threshold,
            min_silence_us=_seconds_to_microseconds(min_silence) if min_silence is not None else None,
            padding_before_us=_seconds_to_microseconds(padding_before) if padding_before is not None else None,
            padding_after_us=_seconds_to_microseconds(padding_after) if padding_after is not None else None,
        )
        reader = CapCutProjectReader(settings)
        writer = CapCutProjectWriter(reader, settings)
        result = remove_silence_use_case(
            reader,
            writer,
            settings,
            selector,
            configuration=config,
            timeout_seconds=timeout,
            audio_stream_index=audio_stream_index,
            max_removal_ratio=max_removal_ratio,
            dry_run=dry_run,
        )
    except (VideoEditorError, ValueError, OSError) as exc:
        stage = getattr(exc, "silence_removal_stage", stage)
        _edit_error(exc, json_output, operation="remove_silence", stage=stage)
    payload = result.model_dump_json(indent=2)
    typer.echo(payload) if json_output else Console().print_json(payload)


@app.command("plan-cuts")
def plan_cuts_command(
    project: Annotated[str | None, typer.Option("--project")] = None,
    project_id: Annotated[str | None, typer.Option("--project-id")] = None,
    project_path: Annotated[Path | None, typer.Option("--project-path")] = None,
    remove: Annotated[
        list[str] | None, typer.Option("--remove", help="Original timeline seconds as start:end.")
    ] = None,
    analysis: Annotated[Path | None, typer.Option("--analysis")] = None,
    max_removal_ratio: Annotated[Decimal, typer.Option("--max-removal-ratio")] = Decimal("0.7"),
    padding_before: Annotated[Decimal | None, typer.Option("--padding-before")] = None,
    padding_after: Annotated[Decimal | None, typer.Option("--padding-after")] = None,
    output: Annotated[
        Path | None, typer.Option("--output", help="Optional path to save the CutPlan JSON.")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json")] = False,
    config_path: Annotated[Path | None, typer.Option("--config")] = None,
    capcut_projects_dir: Annotated[Path | None, typer.Option("--capcut-projects-dir")] = None,
    ffprobe: Annotated[str | None, typer.Option("--ffprobe")] = None,
) -> None:
    """Plan generic removals against the original timeline; do not modify the project."""
    try:
        if (analysis is None) == (not remove):
            raise ValueError("Provide one or more --remove intervals or one --analysis file.")
        settings = load_settings(
            config_path,
            SettingsOverrides(ffprobe=ffprobe, capcut_projects_directory=capcut_projects_dir),
        )
        reader = _project_reader(config_path, capcut_projects_dir, "plan-cuts")
        selector = _selector(project, project_id, project_path)
        if analysis is not None:
            plan = plan_cuts_from_analysis(
                reader,
                settings,
                selector,
                analysis,
                max_removal_ratio=max_removal_ratio,
                padding_before_us=(
                    seconds_to_microseconds(padding_before) if padding_before is not None else None
                ),
                padding_after_us=(
                    seconds_to_microseconds(padding_after) if padding_after is not None else None
                ),
            )
        else:
            intervals = [parse_remove_interval(item) for item in (remove or [])]
            plan = plan_explicit_cuts(
                reader, settings, selector, intervals, max_removal_ratio=max_removal_ratio
            )
        encoded = plan.model_dump_json(indent=2)
        if output is not None:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(encoded + "\n", encoding="utf-8")
    except (VideoEditorError, ValueError, OSError) as exc:
        _edit_error(exc, json_output, operation="plan_cuts")
    if json_output:
        typer.echo(encoded)
    else:
        Console().print_json(encoded)


@app.command("apply-cuts")
def apply_cuts_command(
    project: Annotated[str | None, typer.Option("--project")] = None,
    project_id: Annotated[str | None, typer.Option("--project-id")] = None,
    project_path: Annotated[Path | None, typer.Option("--project-path")] = None,
    plan_path: Annotated[Path | None, typer.Option("--plan")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    json_output: Annotated[bool, typer.Option("--json")] = False,
    config_path: Annotated[Path | None, typer.Option("--config")] = None,
    capcut_projects_dir: Annotated[Path | None, typer.Option("--capcut-projects-dir")] = None,
    ffprobe: Annotated[str | None, typer.Option("--ffprobe")] = None,
) -> None:
    """Apply a previously validated CutPlan to one explicitly selected project."""
    try:
        if plan_path is None:
            raise ValueError("Provide a CutPlan path using --plan.")
        with plan_path.open("rb") as stream:
            payload = stream.read(16 * 1024 * 1024 + 1)
        if len(payload) > 16 * 1024 * 1024:
            raise InvalidCutPlanError("CutPlan JSON exceeds the supported size limit.")
        try:
            plan = CutPlan.model_validate_json(payload)
        except ValidationError as exc:
            raise InvalidCutPlanError("The CutPlan JSON is malformed or invalid.") from exc
        selector = _selector(project, project_id, project_path)
        settings = load_settings(
            config_path,
            SettingsOverrides(ffprobe=ffprobe, capcut_projects_directory=capcut_projects_dir),
        )
        reader = _project_reader(config_path, capcut_projects_dir, "apply-cuts")
        reference = reader.resolve_project(selector)
        if (
            reference.project_id != plan.project_id
            or reference.project_name != plan.project_name
            or (
                plan.project_path is not None
                and reference.project_path.resolve(strict=True)
                != plan.project_path.resolve(strict=True)
            )
        ):
            raise ProjectStateChangedError("The selected project does not match this CutPlan.")
        writer = CapCutProjectWriter(reader, settings)
        result = apply_cut_plan(writer, plan, dry_run=dry_run)
    except (VideoEditorError, ValueError, OSError) as exc:
        _edit_error(exc, json_output)
    typer.echo(result.model_dump_json(indent=2)) if json_output else Console().print_json(
        result.model_dump_json(indent=2)
    )


@app.command("projects")
def projects_command(
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    capcut_projects_dir: Annotated[
        Path | None, typer.Option("--capcut-projects-dir", help="Override the CapCut project root.")
    ] = None,
) -> None:
    """List CapCut drafts using bounded, read-only discovery."""
    try:
        reader = _project_reader(config_path, capcut_projects_dir, "projects")
        projects = list_projects(reader)
    except (VideoEditorError, ValueError) as exc:
        _emit_project_error(exc, json_output)
    if json_output:
        typer.echo(
            json.dumps(
                [item.model_dump(mode="json") for item in projects], ensure_ascii=False, indent=2
            )
        )
    else:
        _render_projects(projects)


def _inspect_options(
    reader: CapCutProjectReader,
    project: str | None,
    project_id: str | None,
    project_path: Path | None,
) -> ProjectSnapshot:
    return inspect_project_use_case(reader, _selector(project, project_id, project_path))


@app.command("inspect")
def inspect_command(
    project: Annotated[
        str | None, typer.Option("--project", help="Select an exact project name.")
    ] = None,
    project_id: Annotated[
        str | None, typer.Option("--project-id", help="Select a project ID.")
    ] = None,
    project_path: Annotated[
        Path | None, typer.Option("--project-path", help="Select a path under the configured root.")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    capcut_projects_dir: Annotated[
        Path | None, typer.Option("--capcut-projects-dir", help="Override the CapCut project root.")
    ] = None,
) -> None:
    """Inspect one CapCut project and its supported timeline structures."""
    try:
        reader = _project_reader(config_path, capcut_projects_dir, "inspect")
        snapshot = _inspect_options(reader, project, project_id, project_path)
    except (VideoEditorError, ValueError) as exc:
        _emit_project_error(exc, json_output)
    if json_output:
        typer.echo(snapshot.model_dump_json(indent=2))
    else:
        Console().print_json(snapshot.model_dump_json(indent=2))


@app.command("snapshot")
def snapshot_command(
    project: Annotated[
        str | None, typer.Option("--project", help="Select an exact project name.")
    ] = None,
    project_id: Annotated[
        str | None, typer.Option("--project-id", help="Select a project ID.")
    ] = None,
    project_path: Annotated[
        Path | None, typer.Option("--project-path", help="Select a path under the configured root.")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    capcut_projects_dir: Annotated[
        Path | None, typer.Option("--capcut-projects-dir", help="Override the CapCut project root.")
    ] = None,
) -> None:
    """Return a normalized read-only ProjectSnapshot."""
    try:
        reader = _project_reader(config_path, capcut_projects_dir, "snapshot")
        snapshot = read_project_snapshot(reader, _selector(project, project_id, project_path))
    except (VideoEditorError, ValueError) as exc:
        _emit_project_error(exc, json_output)
    if json_output:
        typer.echo(snapshot.model_dump_json(indent=2))
    else:
        Console().print_json(snapshot.model_dump_json(indent=2))


@app.command("capabilities")
def capabilities_command(
    project: Annotated[
        str | None, typer.Option("--project", help="Select an exact project name.")
    ] = None,
    project_id: Annotated[
        str | None, typer.Option("--project-id", help="Select a project ID.")
    ] = None,
    project_path: Annotated[
        Path | None, typer.Option("--project-path", help="Select a path under the configured root.")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    capcut_projects_dir: Annotated[
        Path | None, typer.Option("--capcut-projects-dir", help="Override the CapCut project root.")
    ] = None,
) -> None:
    """Report implemented, unsupported, and unverified CapCut capabilities."""
    try:
        reader = _project_reader(config_path, capcut_projects_dir, "capabilities")
        selector_values = (project, project_id, project_path)
        selected = any(value is not None for value in selector_values)
        if selected:
            report = get_project_capabilities(reader, _selector(project, project_id, project_path))
        else:
            report = reader.get_capabilities()
    except (VideoEditorError, ValueError) as exc:
        _emit_project_error(exc, json_output)
    if json_output:
        typer.echo(report.model_dump_json(indent=2))
    else:
        Console().print_json(report.model_dump_json(indent=2))


def main() -> None:
    """Run the CLI and route interrupts to stderr."""
    try:
        app()
    except KeyboardInterrupt:
        stderr_console.print("Interrupted.")
        sys.exit(130)


if __name__ == "__main__":
    main()
