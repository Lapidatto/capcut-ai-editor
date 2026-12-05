"""Shared compact edit-error mapping for local interfaces."""

from __future__ import annotations

from uuid import uuid4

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
)

ERRORS: dict[type[Exception], tuple[str, str, str]] = {
    AmbiguousProjectError: ("PROJECT_AMBIGUOUS", "Select the project by its unique ID or path.", "BLOCKED"),
    AmbiguousAudioStreamError: ("AUDIO_STREAM_AMBIGUOUS", "Select a usable audio stream index.", "BLOCKED"),
    AudioAnalysisTimeoutError: ("MEDIA_ANALYSIS_TIMEOUT", "Media analysis exceeded its timeout.", "FAILED"),
    BackupError: ("BACKUP_FAILED", "A verified backup could not be prepared; no edit was applied.", "FAILED"),
    CapCutProjectOpenError: ("CAPCUT_PROJECT_OPEN", "Close CapCut before applying offline edits.", "BLOCKED"),
    CapCutStateUnknownError: ("CAPCUT_STATE_UNKNOWN", "CapCut process state could not be verified.", "BLOCKED"),
    ConfigurationError: ("CONFIGURATION_INVALID", "The active application configuration is invalid.", "BLOCKED"),
    EmptyTimelineNotAllowedError: ("EMPTY_TIMELINE_NOT_ALLOWED", "The operation would remove all timeline content.", "BLOCKED"),
    FFmpegExecutionError: ("FFMPEG_FAILED", "FFmpeg could not analyze the selected media.", "FAILED"),
    FFmpegUnavailableError: ("FFMPEG_UNAVAILABLE", "FFmpeg is unavailable at its configured location.", "BLOCKED"),
    FFprobeExecutionError: ("FFPROBE_FAILED", "FFprobe could not inspect the selected media.", "FAILED"),
    FFprobeUnavailableError: ("FFPROBE_UNAVAILABLE", "FFprobe is unavailable at its configured location.", "BLOCKED"),
    InvalidAudioStreamError: ("AUDIO_STREAM_INVALID", "The selected audio stream is unavailable or unusable.", "BLOCKED"),
    InvalidCutIntervalError: (
        "INVALID_CUT_INTERVAL",
        "A removal interval is outside the original timeline or has invalid bounds.",
        "BLOCKED",
    ),
    InvalidCutPlanError: ("INVALID_CUT_PLAN", "The CutPlan is invalid or inconsistent.", "BLOCKED"),
    InvalidMediaError: ("MEDIA_INVALID", "The selected media could not be read safely.", "BLOCKED"),
    InvalidProjectReferenceError: ("PROJECT_SELECTOR_INVALID", "Select one project inside the configured project root.", "BLOCKED"),
    InvalidSilenceProfileError: ("SILENCE_PROFILE_INVALID", "Silence profile parameters are invalid.", "BLOCKED"),
    InvalidTemporalRangeError: ("TEMPORAL_RANGE_INVALID", "Media or timeline coordinates are invalid.", "BLOCKED"),
    MediaAudioNotFoundError: ("MEDIA_AUDIO_NOT_FOUND", "No supported audio stream was found.", "BLOCKED"),
    MediaNotFoundError: ("MEDIA_NOT_FOUND", "A media file referenced by the project is unavailable.", "BLOCKED"),
    MediaStateChangedError: ("MEDIA_STATE_CHANGED", "The source media changed during the operation.", "BLOCKED"),
    ProjectAccessError: ("PROJECT_ACCESS_DENIED", "Project files could not be read safely.", "BLOCKED"),
    ProjectEditInProgressError: ("PROJECT_EDIT_IN_PROGRESS", "Another edit or recovery operation is using this project.", "BLOCKED"),
    ProjectIncompatibleError: ("PROJECT_INCOMPATIBLE", "This project is outside the supported writing scope.", "BLOCKED"),
    ProjectIntegrityError: ("PROJECT_STATE_INCONSISTENT", "Project metadata and timeline files are inconsistent.", "BLOCKED"),
    ProjectNotFoundError: ("PROJECT_NOT_FOUND", "No matching CapCut project was found.", "BLOCKED"),
    ProjectStateChangedError: ("PROJECT_STATE_CHANGED", "The project changed during the operation.", "BLOCKED"),
    ProjectValidationError: ("PROJECT_VALIDATION_FAILED", "The staged or written project failed structural validation.", "FAILED"),
    ProjectWriteError: ("PROJECT_WRITE_FAILED", "Writing failed; consult recovery state before retrying.", "FAILED"),
    RecoveryRequiredError: ("RECOVERY_REQUIRED", "Recovery needs attention; do not retry the edit automatically.", "RECOVERY_REQUIRED"),
    RemovalLimitExceededError: ("REMOVAL_LIMIT_EXCEEDED", "The requested removal exceeds the configured limit.", "BLOCKED"),
    UnsupportedAudioTimestampError: ("AUDIO_TIMESTAMP_UNSUPPORTED", "Audio timestamps could not be mapped safely.", "BLOCKED"),
    UnsupportedPlaybackSpeedError: ("PLAYBACK_SPEED_UNSUPPORTED", "This operation requires verified 1x playback.", "BLOCKED"),
    UnsupportedSchemaError: ("PROJECT_SCHEMA_UNSUPPORTED", "This CapCut project schema is not supported.", "BLOCKED"),
    OSError: ("FILE_ACCESS_FAILED", "A local file could not be accessed.", "FAILED"),
    ValueError: ("INVALID_INPUT", "The provided operation arguments are invalid.", "BLOCKED"),
}


def operation_error_payload(
    exc: Exception,
    operation: str,
    *,
    stage: str | None = None,
    operation_id: str | None = None,
) -> dict[str, object]:
    """Map an exception to a truthful, structured result for CLI and MCP callers."""
    code, message, status = (
        "EDIT_OPERATION_FAILED",
        "The operation could not be completed.",
        "FAILED",
    )
    for error_type, details in ERRORS.items():
        if isinstance(exc, error_type):
            code, message, status = details
            break
    state = getattr(exc, "operation_state", {})
    if not isinstance(state, dict):
        state = {}
    effective_stage = stage or getattr(exc, "silence_removal_stage", None)
    known_no_write = isinstance(exc, ERRORS_TYPES_NO_WRITE) or effective_stage in {
        "CONFIGURATION",
        "PREFLIGHT",
        "PROJECT_INSPECTION",
        "MEDIA_ANALYSIS",
        "TIMELINE_MAPPING",
        "CUT_PLANNING",
        "PLAN_LOADING",
        "STRUCTURAL_VALIDATION",
        "BACKUP",
    }
    project_changed = state.get("project_changed", False if known_no_write else None)
    recovered = state.get("recovered", False)
    recovery_available = state.get("recovery_available", False)
    state_known = state.get("state_known", project_changed is not None)
    if isinstance(exc, ProjectWriteError) and state.get("recovered") is True:
        status = "ROLLED_BACK"
        message = "Writing failed; restoration of the original project was verified."
    if isinstance(exc, RecoveryRequiredError) and state.get("recovered") is True:
        status = "ROLLED_BACK"
        message = "An interrupted edit was recovered; this requested edit was not applied."
    payload: dict[str, object] = {
        "status": status,
        "operation": operation,
        "operation_id": (
            operation_id
            or getattr(exc, "silence_removal_operation_id", None)
            or str(uuid4())
        ),
        "error_code": code,
        "message": message,
        "project_changed": project_changed,
        "recovered": recovered,
        "recovery_available": recovery_available,
        "state_known": bool(state_known),
        "stage": effective_stage or "UNKNOWN",
    }
    if state.get("writer_operation_id"):
        payload["writer_operation_id"] = state["writer_operation_id"]
    return payload


ERRORS_TYPES_NO_WRITE = (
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
    RemovalLimitExceededError,
    UnsupportedAudioTimestampError,
    UnsupportedPlaybackSpeedError,
    UnsupportedSchemaError,
    OSError,
    ValueError,
)
