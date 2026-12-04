"""FFmpeg silencedetect profiles, execution, and event parsing."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from video_editor.audio.process import (
    CommandEventLimit,
    CommandTimeout,
    run_bounded_command,
)
from video_editor.audio.tools import resolve_executable
from video_editor.core.errors import (
    AudioAnalysisTimeoutError,
    FFmpegExecutionError,
    FFmpegUnavailableError,
    InvalidSilenceProfileError,
    UnsupportedAudioTimestampError,
)
from video_editor.core.models.audio import (
    AudioStream,
    MediaProbeResult,
    SilenceDetectionConfig,
    SilenceInterval,
)

logger = logging.getLogger(__name__)
MICROSECONDS_PER_SECOND = Decimal(1_000_000)
EVENT_TIME_TOLERANCE_US = 50_000
BOUNDARY_TOLERANCE_US = 100_000
_START_PATTERN = re.compile(r"silence_start:\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))")
_END_PATTERN = re.compile(r"silence_end:\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))")
_DURATION_PATTERN = re.compile(r"silence_duration:\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))")

_PROFILE_DEFAULTS: dict[str, tuple[Decimal, int, int, int]] = {
    "conservative": (Decimal("-45"), 1_000_000, 200_000, 200_000),
    "balanced": (Decimal("-40"), 600_000, 150_000, 150_000),
    "dynamic": (Decimal("-35"), 400_000, 100_000, 100_000),
}


@dataclass(frozen=True)
class ParsedSilenceEvents:
    intervals: tuple[SilenceInterval, ...]
    warnings: tuple[str, ...]


def build_detection_config(
    profile: str = "balanced",
    *,
    threshold_db: Decimal | None = None,
    min_silence_us: int | None = None,
    padding_before_us: int | None = None,
    padding_after_us: int | None = None,
) -> SilenceDetectionConfig:
    """Return validated per-operation settings without changing config files."""
    normalized_profile = profile.strip().casefold() if isinstance(profile, str) else ""
    if normalized_profile not in _PROFILE_DEFAULTS:
        raise InvalidSilenceProfileError("Profile must be conservative, balanced, or dynamic.")
    default_threshold, default_minimum, default_before, default_after = _PROFILE_DEFAULTS[
        normalized_profile
    ]
    threshold = default_threshold if threshold_db is None else threshold_db
    if isinstance(threshold, bool):
        raise InvalidSilenceProfileError("Threshold must be a finite number in dBFS.")
    try:
        threshold = Decimal(str(threshold))
    except (InvalidOperation, ValueError) as exc:
        raise InvalidSilenceProfileError("Threshold must be a finite number in dBFS.") from exc
    if not threshold.is_finite() or threshold > 0 or threshold < -100:
        raise InvalidSilenceProfileError("Threshold must be finite and between -100 and 0 dBFS.")
    try:
        return SilenceDetectionConfig(
            profile=normalized_profile,
            threshold_db=threshold,
            min_silence_us=default_minimum if min_silence_us is None else min_silence_us,
            padding_before_us=default_before if padding_before_us is None else padding_before_us,
            padding_after_us=default_after if padding_after_us is None else padding_after_us,
        )
    except ValueError as exc:
        raise InvalidSilenceProfileError(
            "Minimum duration must be positive and padding values must be non-negative and bounded."
        ) from exc


def _seconds_to_us(value: str, label: str) -> int:
    try:
        seconds = Decimal(value)
    except InvalidOperation as exc:
        raise FFmpegExecutionError(f"FFmpeg returned an invalid {label} timestamp.") from exc
    if not seconds.is_finite():
        raise FFmpegExecutionError(f"FFmpeg returned a non-finite {label} timestamp.")
    return int((seconds * MICROSECONDS_PER_SECOND).to_integral_value(rounding=ROUND_HALF_UP))


def parse_silencedetect_events(
    lines: tuple[str, ...] | list[str],
    *,
    timestamp_origin_us: int,
    min_silence_us: int,
    verified_audio_end_us: int | None,
    process_succeeded: bool,
) -> ParsedSilenceEvents:
    """Parse FFmpeg PTS events into media-relative, validated intervals."""
    if not process_succeeded:
        raise FFmpegExecutionError("Silence events cannot be accepted after a failed FFmpeg run.")
    if timestamp_origin_us < -BOUNDARY_TOLERANCE_US:
        raise UnsupportedAudioTimestampError(
            "A negative media timestamp origin cannot be mapped safely to source coordinates."
        )
    current_start_us: int | None = None
    intervals: list[SilenceInterval] = []
    warnings: list[str] = []
    last_end_us = 0
    for line in lines:
        start_match = _START_PATTERN.search(line)
        end_match = _END_PATTERN.search(line)
        if start_match is not None:
            if current_start_us is not None:
                raise FFmpegExecutionError("FFmpeg emitted a second silence start before its end.")
            current_start_us = (
                _seconds_to_us(start_match.group(1), "silence start") - timestamp_origin_us
            )
            if current_start_us < 0:
                if current_start_us >= -BOUNDARY_TOLERANCE_US:
                    current_start_us = 0
                    warnings.append(
                        "A sub-100 ms negative timestamp offset was clamped to media start."
                    )
                else:
                    raise UnsupportedAudioTimestampError(
                        "A silence event precedes the verified media timestamp origin."
                    )
            if current_start_us < last_end_us:
                raise FFmpegExecutionError("FFmpeg silence events are not ordered in time.")
        if end_match is None:
            continue
        if current_start_us is None:
            raise FFmpegExecutionError("FFmpeg emitted a silence end without a matching start.")
        end_us = _seconds_to_us(end_match.group(1), "silence end") - timestamp_origin_us
        duration_match = _DURATION_PATTERN.search(line)
        reported_duration_us = (
            _seconds_to_us(duration_match.group(1), "silence duration")
            if duration_match is not None
            else None
        )
        if end_us <= current_start_us:
            raise FFmpegExecutionError("FFmpeg returned a non-positive silence interval.")
        if (
            reported_duration_us is not None
            and abs(reported_duration_us - (end_us - current_start_us)) > EVENT_TIME_TOLERANCE_US
        ):
            raise FFmpegExecutionError(
                "FFmpeg silence duration disagrees with its event boundaries."
            )
        end_us = _clamp_end_to_bound(end_us, verified_audio_end_us, warnings)
        if end_us <= current_start_us:
            raise FFmpegExecutionError(
                "The silence interval falls outside the verified audio range."
            )
        if end_us - current_start_us >= min_silence_us:
            intervals.append(
                SilenceInterval(
                    start_us=current_start_us,
                    end_us=end_us,
                    duration_us=end_us - current_start_us,
                )
            )
        last_end_us = end_us
        current_start_us = None

    if current_start_us is not None:
        if verified_audio_end_us is None:
            raise FFmpegExecutionError(
                "FFmpeg output ended inside silence without a verified audio end timestamp."
            )
        end_us = _clamp_end_to_bound(verified_audio_end_us, verified_audio_end_us, warnings)
        if end_us <= current_start_us:
            raise FFmpegExecutionError("The open silence event has no valid audio duration.")
        intervals.append(
            SilenceInterval(
                start_us=current_start_us,
                end_us=end_us,
                duration_us=end_us - current_start_us,
            )
        )
        warnings.append("The final silence end was inferred from the verified audio-stream limit.")
    if verified_audio_end_us is not None:
        for interval in intervals:
            if interval.end_us > verified_audio_end_us:
                raise FFmpegExecutionError(
                    "A silence event exceeds the verified audio-stream limit."
                )
    return ParsedSilenceEvents(tuple(intervals), tuple(dict.fromkeys(warnings)))


def _clamp_end_to_bound(end_us: int, bound_us: int | None, warnings: list[str]) -> int:
    if bound_us is None or end_us <= bound_us:
        return end_us
    excess = end_us - bound_us
    if excess <= BOUNDARY_TOLERANCE_US:
        warnings.append("A silence end within 100 ms of the audio limit was clamped to that limit.")
        return bound_us
    raise FFmpegExecutionError("FFmpeg reported a silence end beyond the audio-stream limit.")


def verified_audio_end_us(media: MediaProbeResult, stream: AudioStream) -> int | None:
    """Return the media-relative stream end only when metadata establishes it."""
    origin = media.timestamp_origin_us
    if origin is None:
        if stream.start_time_us not in (None, 0):
            raise UnsupportedAudioTimestampError(
                "Audio has a displaced start time but the media timestamp origin is unknown."
            )
        origin = 0
    if stream.start_time_us is None:
        if origin != 0:
            raise UnsupportedAudioTimestampError(
                "The audio-stream start time is missing for displaced media timestamps."
            )
        stream_start_us = 0
    else:
        stream_start_us = stream.start_time_us - origin
    if stream_start_us < 0:
        raise UnsupportedAudioTimestampError("The audio stream starts before the media origin.")
    if stream.duration_us is not None:
        return stream_start_us + stream.duration_us
    if not media.video_streams and media.duration_us is not None:
        return media.duration_us
    return None


def detect_silences(
    media: MediaProbeResult,
    stream: AudioStream,
    configuration: SilenceDetectionConfig,
    *,
    executable: str = "ffmpeg",
    timeout_seconds: float = 3600,
) -> ParsedSilenceEvents:
    """Run FFmpeg's read-only silencedetect filter for one probed stream."""
    tool = resolve_executable(executable)
    if tool is None:
        raise FFmpegUnavailableError("FFmpeg is not available at its configured location.")
    audio_end = verified_audio_end_us(media, stream)
    threshold = format(configuration.threshold_db, "f")
    duration = _format_seconds(configuration.min_silence_us)
    filter_expression = f"silencedetect=noise={threshold}dB:d={duration}:mono=0"
    arguments = [
        tool,
        "-hide_banner",
        "-nostats",
        "-nostdin",
        "-loglevel",
        "info",
        "-copyts",
        "-i",
        str(media.media_path),
        "-map",
        f"0:{stream.stream_index}",
        "-af",
        filter_expression,
        "-vn",
        "-sn",
        "-dn",
        "-f",
        "null",
        "-",
    ]
    try:
        command = run_bounded_command(
            arguments,
            timeout_seconds=timeout_seconds,
            capture_stdout=False,
            stderr_event_match="silence_",
        )
    except CommandTimeout as exc:
        raise AudioAnalysisTimeoutError("FFmpeg exceeded its execution timeout.") from exc
    except CommandEventLimit as exc:
        raise FFmpegExecutionError(
            "FFmpeg returned too many silence events to process safely."
        ) from exc
    except OSError as exc:
        raise FFmpegUnavailableError("FFmpeg could not be started.") from exc
    if command.returncode != 0:
        logger.warning(
            "tool=ffmpeg status=failed returncode=%d stderr_tail=%s",
            command.returncode,
            command.stderr_tail[-2000:],
        )
        raise FFmpegExecutionError("FFmpeg could not analyze the selected audio stream.")
    origin = media.timestamp_origin_us
    if origin is None:
        origin = 0
    return parse_silencedetect_events(
        command.matched_stderr_lines,
        timestamp_origin_us=origin,
        min_silence_us=configuration.min_silence_us,
        verified_audio_end_us=audio_end,
        process_succeeded=True,
    )


def _format_seconds(microseconds: int) -> str:
    value = Decimal(microseconds) / MICROSECONDS_PER_SECOND
    return format(value.normalize(), "f")
