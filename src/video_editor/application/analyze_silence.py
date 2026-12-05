"""Application use cases for direct and project-based silence analysis."""

from __future__ import annotations

import logging
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

from video_editor.application.inspect_project import inspect_project
from video_editor.audio.ffprobe import probe_media
from video_editor.audio.silence_detector import (
    ParsedSilenceEvents,
    build_detection_config,
    detect_silences,
)
from video_editor.core.contracts import ProjectReader
from video_editor.core.errors import (
    AmbiguousAudioStreamError,
    ConcurrentProjectChangeError,
    InvalidAudioStreamError,
    InvalidTemporalRangeError,
    MediaAudioNotFoundError,
    MediaNotFoundError,
    ProjectIncompatibleError,
    UnsupportedPlaybackSpeedError,
)
from video_editor.core.models.audio import (
    AudioStream,
    MediaProbeResult,
    SilenceAnalysisResult,
    SilenceDetectionConfig,
    SilenceInterval,
    TimelineSilenceInterval,
)
from video_editor.core.models.editing import MAX_1X_DURATION_ROUNDING_US
from video_editor.core.models.project import ProjectSelector, ProjectSnapshot
from video_editor.core.models.timeline import TimelineSegment

logger = logging.getLogger(__name__)
TEMPORAL_TOLERANCE_US = 1_000
UNSUPPORTED_PROJECT_FEATURES = {
    "audio_tracks",
    "captions_or_text",
    "effects",
    "external_audio_references",
    "multiple_media_assets",
    "multiple_video_tracks",
    "playback_speed_changes",
    "transitions",
    "unknown_material_groups",
    "unknown_track_types",
}


def select_audio_stream(
    probe: MediaProbeResult, requested_stream_index: int | None = None
) -> AudioStream:
    if not probe.audio_streams:
        raise MediaAudioNotFoundError("No audio stream was found in the media file.")
    valid = [
        stream
        for stream in probe.audio_streams
        if stream.codec and stream.sample_rate is not None and stream.channels is not None
    ]
    if requested_stream_index is not None:
        selected = next(
            (
                stream
                for stream in probe.audio_streams
                if stream.stream_index == requested_stream_index
            ),
            None,
        )
        if selected is None or selected not in valid:
            raise InvalidAudioStreamError(
                "The selected stream index does not identify a usable audio stream."
            )
        return selected
    if len(valid) == 1:
        return valid[0]
    if len(valid) > 1:
        raise AmbiguousAudioStreamError(
            "The media has multiple usable audio streams; select one by stream index."
        )
    raise InvalidAudioStreamError("Audio streams were present but none had usable metadata.")


def _silence_result(
    probe: MediaProbeResult,
    audio_stream: AudioStream,
    configuration: SilenceDetectionConfig,
    parsed: ParsedSilenceEvents,
    *,
    operation_id: UUID | None = None,
    project_id: str | None = None,
    project_name: str | None = None,
    project_fingerprint: str | None = None,
    timeline_duration_us: int | None = None,
    timeline_silences: list[TimelineSilenceInterval] | None = None,
) -> SilenceAnalysisResult:
    warnings = [*probe.warnings, *parsed.warnings]
    if probe.audio_streams and all(
        len(parsed.intervals) == 1
        and parsed.intervals[0].start_us == 0
        and probe.duration_us is not None
        and parsed.intervals[0].end_us >= probe.duration_us - TEMPORAL_TOLERANCE_US
        for _ in (0,)
    ):
        warnings.append("The complete verified audio range was detected as silent.")
    intervals = list(parsed.intervals)
    mapped = timeline_silences or []
    logger.info(
        "operation_id=%s operation=analyze_silence media=ffmpeg profile=%s "
        "duration_us=%s silence_count=%d result=success",
        operation_id or uuid4(),
        configuration.profile,
        probe.duration_us,
        len(intervals),
    )
    return SilenceAnalysisResult(
        operation_id=operation_id or uuid4(),
        profile=configuration.profile,
        effective_configuration=configuration,
        media=probe,
        audio_stream=audio_stream,
        detected_silences=intervals,
        total_silence_us=sum(item.duration_us for item in intervals),
        warnings=list(dict.fromkeys(warnings)),
        project_id=project_id,
        project_name=project_name,
        project_fingerprint=project_fingerprint,
        timeline_duration_us=timeline_duration_us,
        timeline_silences=mapped,
        total_timeline_silence_us=(
            sum(item.duration_us for item in mapped) if project_id else None
        ),
    )


def analyze_media_silence(
    media_path: Path,
    *,
    ffmpeg_executable: str = "ffmpeg",
    ffprobe_executable: str = "ffprobe",
    timeout_seconds: float = 3600,
    audio_stream_index: int | None = None,
    configuration: SilenceDetectionConfig | None = None,
) -> SilenceAnalysisResult:
    selected_configuration = configuration or build_detection_config()
    probe = probe_media(
        media_path,
        executable=ffprobe_executable,
        timeout_seconds=min(timeout_seconds, 300),
    )
    audio_stream = select_audio_stream(probe, audio_stream_index)
    parsed = detect_silences(
        probe,
        audio_stream,
        selected_configuration,
        executable=ffmpeg_executable,
        timeout_seconds=timeout_seconds,
    )
    return _silence_result(
        probe,
        audio_stream,
        selected_configuration,
        parsed,
        operation_id=uuid4(),
    )


def _validate_snapshot(snapshot: ProjectSnapshot) -> tuple[Path, list[TimelineSegment]]:
    if snapshot.compatibility.schema_status != "SUPPORTED":
        raise ProjectIncompatibleError("The project timeline schema is not supported.")
    detected = {
        item.feature
        for item in snapshot.compatibility.detected_features
        if item.status == "DETECTED"
    }
    unsupported = sorted(detected & UNSUPPORTED_PROJECT_FEATURES)
    if unsupported:
        raise ProjectIncompatibleError(
            "The project contains unsupported audio-analysis features: " + ", ".join(unsupported)
        )
    if len(snapshot.timeline.tracks) != 1 or snapshot.timeline.tracks[0].track_type != "video":
        raise ProjectIncompatibleError("Silence analysis requires one primary video track.")
    track = snapshot.timeline.tracks[0]
    if not track.segments:
        raise ProjectIncompatibleError("The project contains no video segments to analyze.")
    referenced_ids = {segment.asset_id for segment in track.segments}
    if None in referenced_ids or len(referenced_ids) != 1:
        raise ProjectIncompatibleError("All segments must reference one shared video asset.")
    asset_id = next(iter(referenced_ids))
    asset = next((item for item in snapshot.media_assets if item.asset_id == asset_id), None)
    if asset is None or asset.media_type != "video":
        raise ProjectIncompatibleError("The timeline segment's video media reference is invalid.")
    if asset.exists is False:
        raise MediaNotFoundError("The video asset referenced by the project is unavailable.")
    if asset.file_path is None:
        raise MediaNotFoundError("The video asset has no supported local file path.")
    path = asset.file_path
    if not path.is_file():
        raise MediaNotFoundError("The video asset referenced by the project is unavailable.")
    seen_ids: set[str] = set()
    sorted_segments = sorted(track.segments, key=lambda item: item.timeline_start_us)
    previous_timeline_end = 0
    for segment in sorted_segments:
        if segment.segment_id in seen_ids:
            raise InvalidTemporalRangeError("The project contains duplicate segment identifiers.")
        seen_ids.add(segment.segment_id)
        if segment.playback_speed is None or segment.playback_speed != Decimal("1"):
            raise UnsupportedPlaybackSpeedError(
                "Project analysis currently requires a known 1x segment playback speed."
            )
        if (
            abs(segment.source_duration_us - segment.timeline_duration_us)
            > MAX_1X_DURATION_ROUNDING_US
        ):
            raise InvalidTemporalRangeError(
                "A 1x segment has inconsistent source and timeline durations."
            )
        if segment.timeline_start_us < previous_timeline_end:
            raise InvalidTemporalRangeError("Project video segments overlap in the timeline.")
        previous_timeline_end = segment.timeline_start_us + segment.timeline_duration_us
    if (
        snapshot.timeline.duration_us is not None
        and previous_timeline_end
        > snapshot.timeline.duration_us + MAX_1X_DURATION_ROUNDING_US
    ):
        raise InvalidTemporalRangeError("A video segment exceeds the reported timeline duration.")
    return path, sorted_segments


def map_silences_to_timeline(
    asset_id: str,
    segments: list[TimelineSegment],
    detected_silences: list[SilenceInterval],
    media_duration_us: int,
    *,
    timeline_duration_us: int | None = None,
) -> list[TimelineSilenceInterval]:
    """Intersect media silences with each 1x source interval and map to timeline."""
    mapped: list[TimelineSilenceInterval] = []
    for segment in segments:
        source_start = segment.source_start_us
        source_end = source_start + segment.source_duration_us
        timeline_start_bound = segment.timeline_start_us
        timeline_end_bound = timeline_start_bound + segment.timeline_duration_us
        if timeline_duration_us is not None:
            timeline_end_bound = min(timeline_end_bound, timeline_duration_us)
        if source_end > media_duration_us + TEMPORAL_TOLERANCE_US:
            raise InvalidTemporalRangeError(
                f"Segment {segment.segment_id} exceeds the probed media duration."
            )
        for silence in detected_silences:
            intersection_start = max(source_start, silence.start_us)
            intersection_end = min(source_end, silence.end_us)
            if intersection_end <= intersection_start:
                continue
            timeline_start = segment.timeline_start_us + intersection_start - source_start
            if timeline_start < timeline_start_bound or timeline_start >= timeline_end_bound:
                continue
            timeline_end = min(
                timeline_end_bound,
                timeline_start + intersection_end - intersection_start,
            )
            if timeline_end <= timeline_start:
                continue
            mapped_duration = timeline_end - timeline_start
            mapped_source_end = intersection_start + mapped_duration
            mapped.append(
                TimelineSilenceInterval(
                    asset_id=asset_id,
                    segment_id=segment.segment_id,
                    source_start_us=intersection_start,
                    source_end_us=mapped_source_end,
                    timeline_start_us=timeline_start,
                    timeline_end_us=timeline_end,
                    duration_us=mapped_duration,
                )
            )
    return sorted(mapped, key=lambda item: (item.timeline_start_us, item.segment_id))


def analyze_project_silence(
    reader: ProjectReader,
    selector: ProjectSelector,
    *,
    ffmpeg_executable: str = "ffmpeg",
    ffprobe_executable: str = "ffprobe",
    timeout_seconds: float = 3600,
    audio_stream_index: int | None = None,
    configuration: SilenceDetectionConfig | None = None,
    operation_id: UUID | None = None,
) -> SilenceAnalysisResult:
    selected_configuration = configuration or build_detection_config()
    snapshot = inspect_project(reader, selector)
    return analyze_project_snapshot_silence(
        reader,
        snapshot,
        ffmpeg_executable=ffmpeg_executable,
        ffprobe_executable=ffprobe_executable,
        timeout_seconds=timeout_seconds,
        audio_stream_index=audio_stream_index,
        configuration=selected_configuration,
        operation_id=operation_id,
    )


def analyze_project_snapshot_silence(
    reader: ProjectReader,
    snapshot: ProjectSnapshot,
    *,
    ffmpeg_executable: str = "ffmpeg",
    ffprobe_executable: str = "ffprobe",
    timeout_seconds: float = 3600,
    audio_stream_index: int | None = None,
    configuration: SilenceDetectionConfig | None = None,
    operation_id: object | None = None,
) -> SilenceAnalysisResult:
    """Analyze a previously inspected project snapshot without rediscovery."""
    selected_configuration = configuration or build_detection_config()
    asset_path, segments = _validate_snapshot(snapshot)
    probe = probe_media(
        asset_path,
        executable=ffprobe_executable,
        timeout_seconds=min(timeout_seconds, 300),
    )
    audio_stream = select_audio_stream(probe, audio_stream_index)
    if probe.duration_us is None:
        raise InvalidTemporalRangeError("FFprobe did not provide a reliable media duration.")
    parsed = detect_silences(
        probe,
        audio_stream,
        selected_configuration,
        executable=ffmpeg_executable,
        timeout_seconds=timeout_seconds,
    )
    mapped = map_silences_to_timeline(
        str(segments[0].asset_id),
        segments,
        list(parsed.intervals),
        probe.duration_us,
        timeline_duration_us=snapshot.timeline.duration_us,
    )
    final_snapshot = reader.inspect_project(snapshot.project_reference)
    if final_snapshot.project_fingerprint != snapshot.project_fingerprint:
        raise ConcurrentProjectChangeError(
            "The CapCut project changed during audio analysis; no result was returned."
        )
    return _silence_result(
        probe,
        audio_stream,
        selected_configuration,
        parsed,
        operation_id=operation_id or uuid4(),
        project_id=snapshot.project_reference.project_id,
        project_name=snapshot.project_reference.project_name,
        project_fingerprint=snapshot.project_fingerprint,
        timeline_duration_us=snapshot.timeline.duration_us,
        timeline_silences=mapped,
    )
