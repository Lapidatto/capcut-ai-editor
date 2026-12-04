"""Read-only media inspection using the configured FFprobe executable."""

from __future__ import annotations

import json
import logging
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from typing import Any

from video_editor.audio.process import (
    CommandOutputLimit,
    CommandTimeout,
    run_bounded_command,
)
from video_editor.audio.tools import resolve_executable
from video_editor.core.errors import (
    AudioAnalysisTimeoutError,
    FFprobeExecutionError,
    FFprobeUnavailableError,
    InvalidMediaError,
    MediaNotFoundError,
)
from video_editor.core.models.audio import AudioStream, MediaProbeResult, VideoStream

logger = logging.getLogger(__name__)
MICROSECONDS_PER_SECOND = Decimal(1_000_000)
PROBE_STDOUT_LIMIT = 8 * 1024 * 1024
SHOW_ENTRIES = (
    "format=duration,start_time:"
    "stream=index,codec_type,codec_name,sample_rate,channels,width,height,"
    "avg_frame_rate,r_frame_rate,nb_frames,time_base,start_time,duration"
)


def _time_value(value: object, label: str) -> Decimal | None:
    if value in (None, "", "N/A"):
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise InvalidMediaError(f"FFprobe returned an invalid {label} value.") from exc
    if not result.is_finite():
        raise InvalidMediaError(f"FFprobe returned a non-finite {label} value.")
    return result


def _microseconds(value: Decimal | None) -> int | None:
    if value is None:
        return None
    return int((value * MICROSECONDS_PER_SECOND).to_integral_value(rounding=ROUND_HALF_UP))


def _positive_int(value: object, label: str) -> int | None:
    if value in (None, "", "N/A"):
        return None
    try:
        parsed = int(str(value))
    except (TypeError, ValueError) as exc:
        raise InvalidMediaError(f"FFprobe returned an invalid {label} value.") from exc
    if parsed <= 0:
        return None
    return parsed


def _stream_index(value: object) -> int:
    try:
        index = int(str(value))
    except (TypeError, ValueError) as exc:
        raise InvalidMediaError("FFprobe returned a stream without a valid index.") from exc
    if index < 0:
        raise InvalidMediaError("FFprobe returned a stream with a negative index.")
    return index


def _frame_rate(value: object) -> Decimal | None:
    if value in (None, "", "N/A", "0/0"):
        return None
    try:
        raw = str(value)
        if "/" in raw:
            numerator, denominator = raw.split("/", maxsplit=1)
            divisor = Decimal(denominator)
            if divisor == 0:
                return None
            result = Decimal(numerator) / divisor
        else:
            result = Decimal(raw)
    except (InvalidOperation, ValueError) as exc:
        raise InvalidMediaError("FFprobe returned an invalid video frame rate.") from exc
    if not result.is_finite() or result <= 0:
        return None
    return result


def _parse_probe(payload: dict[str, Any], media_path: Path) -> MediaProbeResult:
    format_data = payload.get("format")
    if format_data is not None and not isinstance(format_data, dict):
        raise InvalidMediaError("FFprobe returned an invalid format section.")
    raw_streams = payload.get("streams")
    if not isinstance(raw_streams, list):
        raise InvalidMediaError("FFprobe did not return a stream list.")
    if not raw_streams:
        raise InvalidMediaError("FFprobe found no media streams.")

    format_start = _time_value(
        format_data.get("start_time") if isinstance(format_data, dict) else None,
        "container start time",
    )
    format_duration = _time_value(
        format_data.get("duration") if isinstance(format_data, dict) else None,
        "container duration",
    )
    audio_streams: list[AudioStream] = []
    video_streams: list[VideoStream] = []
    stream_starts: list[Decimal] = []
    stream_ends: list[Decimal] = []
    warnings: list[str] = []

    for raw_stream in raw_streams:
        if not isinstance(raw_stream, dict):
            raise InvalidMediaError("FFprobe returned a malformed stream entry.")
        stream_type = raw_stream.get("codec_type")
        if stream_type not in {"audio", "video"}:
            continue
        index = _stream_index(raw_stream.get("index"))
        start = _time_value(raw_stream.get("start_time"), "stream start time")
        duration = _time_value(raw_stream.get("duration"), "stream duration")
        if start is not None:
            stream_starts.append(start)
        if start is not None and duration is not None and duration > 0:
            stream_ends.append(start + duration)
        if stream_type == "audio":
            audio_streams.append(
                AudioStream(
                    stream_index=index,
                    codec=_optional_string(raw_stream.get("codec_name")),
                    sample_rate=_positive_int(raw_stream.get("sample_rate"), "audio sample rate"),
                    channels=_positive_int(raw_stream.get("channels"), "audio channel count"),
                    duration_us=_microseconds(duration)
                    if duration is not None and duration > 0
                    else None,
                    start_time_us=_microseconds(start),
                )
            )
        else:
            video_streams.append(
                VideoStream(
                    stream_index=index,
                    codec=_optional_string(raw_stream.get("codec_name")),
                    width=_positive_int(raw_stream.get("width"), "video width"),
                    height=_positive_int(raw_stream.get("height"), "video height"),
                    frame_rate=_frame_rate(
                        raw_stream.get("avg_frame_rate") or raw_stream.get("r_frame_rate")
                    ),
                    real_frame_rate=_frame_rate(raw_stream.get("r_frame_rate")),
                    average_frame_rate=_frame_rate(raw_stream.get("avg_frame_rate")),
                    frame_count=_positive_int(raw_stream.get("nb_frames"), "video frame count"),
                    timebase=_optional_string(raw_stream.get("time_base")),
                    duration_us=_microseconds(duration)
                    if duration is not None and duration > 0
                    else None,
                    start_time_us=_microseconds(start),
                )
            )

    if format_start is not None:
        origin = format_start
    elif stream_starts:
        origin = min(stream_starts)
        if origin != 0:
            warnings.append(
                "Container start time is absent; earliest stream start became media origin."
            )
    else:
        origin = Decimal(0)
        warnings.append("Media timestamps are missing; zero was used as the media origin.")

    duration_candidates = [end - origin for end in stream_ends if end >= origin]
    if duration_candidates:
        duration = max(duration_candidates)
    elif format_duration is not None:
        if format_duration >= origin:
            duration = format_duration - origin
        elif origin == 0:
            duration = format_duration
        else:
            duration = None
    else:
        duration = None
    duration_us = _microseconds(duration)
    if duration_us is None:
        warnings.append("A reliable media duration was not available from FFprobe.")
    if format_start is None:
        warnings.append(
            "Container start time was unavailable; media timestamps use the inferred origin."
        )
    if not video_streams:
        warnings.append("No video stream was found; media analysis is audio-only.")
    if not audio_streams:
        warnings.append("No audio stream was found.")
    return MediaProbeResult(
        media_path=media_path,
        duration_us=duration_us,
        container_start_time_us=_microseconds(format_start),
        timestamp_origin_us=_microseconds(origin),
        video_streams=video_streams,
        audio_streams=audio_streams,
        warnings=list(dict.fromkeys(warnings)),
    )


def _optional_string(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def probe_media(
    media_path: Path,
    *,
    executable: str = "ffprobe",
    timeout_seconds: float = 60,
) -> MediaProbeResult:
    """Inspect a local media file without decoding or modifying it."""
    path = media_path.expanduser()
    try:
        resolved_path = path.resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise MediaNotFoundError("The requested media file is unavailable.") from exc
    if not resolved_path.is_file():
        raise MediaNotFoundError("The requested media path is not a file.")
    tool = resolve_executable(executable)
    if tool is None:
        raise FFprobeUnavailableError("FFprobe is not available at its configured location.")
    arguments = [
        tool,
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-show_entries",
        SHOW_ENTRIES,
        "-of",
        "json",
        str(resolved_path),
    ]
    try:
        command = run_bounded_command(
            arguments,
            timeout_seconds=timeout_seconds,
            capture_stdout=True,
            stdout_limit=PROBE_STDOUT_LIMIT,
        )
    except CommandTimeout as exc:
        raise AudioAnalysisTimeoutError("FFprobe exceeded its execution timeout.") from exc
    except CommandOutputLimit as exc:
        raise InvalidMediaError(
            "FFprobe metadata output exceeded the supported size limit."
        ) from exc
    except OSError as exc:
        raise FFprobeUnavailableError("FFprobe could not be started.") from exc
    if command.returncode != 0:
        logger.warning(
            "tool=ffprobe status=failed returncode=%d stderr_tail=%s",
            command.returncode,
            command.stderr_tail[-2000:],
        )
        raise FFprobeExecutionError("FFprobe could not inspect the requested media.")
    try:
        payload = json.loads(command.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InvalidMediaError("FFprobe returned invalid JSON for the requested media.") from exc
    if not isinstance(payload, dict):
        raise InvalidMediaError("FFprobe returned an unsupported JSON structure.")
    return _parse_probe(payload, resolved_path)


def has_constant_video_frame_timing(
    media_path: Path,
    *,
    expected_frame_rate: Decimal | None,
    timebase: str | None,
    executable: str = "ffprobe",
    timeout_seconds: float = 120,
) -> bool:
    """Verify every decoded video presentation timestamp has one constant step."""
    if expected_frame_rate is None or timebase is None:
        return False
    try:
        timebase_numerator, timebase_denominator = (
            int(part) for part in timebase.split("/", maxsplit=1)
        )
        if timebase_numerator <= 0 or timebase_denominator <= 0:
            return False
        expected_step = (
            Fraction(1, 1)
            / Fraction(expected_frame_rate)
            / Fraction(timebase_numerator, timebase_denominator)
        )
    except (ValueError, ZeroDivisionError):
        return False
    if expected_step.denominator != 1:
        return False
    resolved_path = media_path.expanduser().resolve(strict=True)
    tool = resolve_executable(executable)
    if tool is None:
        raise FFprobeUnavailableError("FFprobe is not available at its configured location.")
    arguments = [
        tool,
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_frames",
        "-show_entries",
        "frame=best_effort_timestamp",
        "-of",
        "json",
        str(resolved_path),
    ]
    try:
        command = run_bounded_command(
            arguments,
            timeout_seconds=timeout_seconds,
            capture_stdout=True,
            stdout_limit=PROBE_STDOUT_LIMIT,
        )
    except (CommandTimeout, CommandOutputLimit):
        return False
    except OSError as exc:
        raise FFprobeUnavailableError(
            "FFprobe could not inspect video presentation timestamps."
        ) from exc
    if command.returncode != 0:
        raise FFprobeExecutionError("FFprobe could not inspect video presentation timestamps.")
    try:
        payload = json.loads(command.stdout.decode("utf-8"))
        frames = payload.get("frames")
        if not isinstance(frames, list):
            return False
        timestamps = [int(frame["best_effort_timestamp"]) for frame in frames]
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        return False
    if len(timestamps) < 2:
        return False
    steps = [right - left for left, right in zip(timestamps, timestamps[1:], strict=False)]
    return all(step == expected_step.numerator for step in steps)
