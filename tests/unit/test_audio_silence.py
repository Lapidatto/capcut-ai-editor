import json
from decimal import Decimal
from pathlib import Path

import pytest

from video_editor.application.analyze_silence import map_silences_to_timeline, select_audio_stream
from video_editor.audio import ffprobe as ffprobe_module
from video_editor.audio.ffprobe import _parse_probe
from video_editor.audio.process import CommandResult
from video_editor.audio.silence_detector import (
    build_detection_config,
    parse_silencedetect_events,
)
from video_editor.core.errors import (
    AmbiguousAudioStreamError,
    FFmpegExecutionError,
    InvalidSilenceProfileError,
)
from video_editor.core.models.audio import AudioStream, MediaProbeResult, SilenceInterval
from video_editor.core.models.timeline import TimelineSegment


def test_profiles_and_custom_values_are_validated() -> None:
    balanced = build_detection_config()
    assert balanced.threshold_db == Decimal("-40")
    assert balanced.min_silence_us == 600_000
    customized = build_detection_config(threshold_db=Decimal("-38.5"), min_silence_us=800_000)
    assert customized.threshold_db == Decimal("-38.5")
    assert customized.min_silence_us == 800_000
    with pytest.raises(InvalidSilenceProfileError):
        build_detection_config("unknown")
    with pytest.raises(InvalidSilenceProfileError):
        build_detection_config(threshold_db=Decimal("NaN"))


def test_parser_handles_middle_and_trailing_silence_with_verified_end() -> None:
    result = parse_silencedetect_events(
        (
            "[silencedetect] silence_start: 5.000",
            "[silencedetect] silence_end: 7.000 | silence_duration: 2.000",
            "[silencedetect] silence_start: 17.000",
        ),
        timestamp_origin_us=0,
        min_silence_us=600_000,
        verified_audio_end_us=20_000_000,
        process_succeeded=True,
    )
    assert [(item.start_us, item.end_us) for item in result.intervals] == [
        (5_000_000, 7_000_000),
        (17_000_000, 20_000_000),
    ]
    assert result.warnings


def test_parser_offsets_timestamps_and_rejects_unverified_open_event() -> None:
    result = parse_silencedetect_events(
        ("silence_start: 2.000", "silence_end: 5.000 | silence_duration: 3.000"),
        timestamp_origin_us=2_000_000,
        min_silence_us=600_000,
        verified_audio_end_us=3_000_000,
        process_succeeded=True,
    )
    assert (result.intervals[0].start_us, result.intervals[0].end_us) == (0, 3_000_000)
    with pytest.raises(FFmpegExecutionError):
        parse_silencedetect_events(
            ("silence_start: 1.000",),
            timestamp_origin_us=0,
            min_silence_us=600_000,
            verified_audio_end_us=None,
            process_succeeded=True,
        )


def test_timeline_mapping_intersects_silence_per_segment() -> None:
    segments = [
        TimelineSegment(
            segment_id="first",
            track_id="v1",
            asset_id="asset",
            source_start_us=0,
            source_duration_us=5_000_000,
            timeline_start_us=0,
            timeline_duration_us=5_000_000,
            playback_speed=Decimal("1"),
        ),
        TimelineSegment(
            segment_id="second",
            track_id="v1",
            asset_id="asset",
            source_start_us=8_000_000,
            source_duration_us=4_000_000,
            timeline_start_us=5_000_000,
            timeline_duration_us=4_000_000,
            playback_speed=Decimal("1"),
        ),
    ]
    mapped = map_silences_to_timeline(
        "asset",
        segments,
        [SilenceInterval(start_us=4_000_000, end_us=9_000_000, duration_us=5_000_000)],
        12_000_000,
    )
    assert [(item.segment_id, item.timeline_start_us, item.timeline_end_us) for item in mapped] == [
        ("first", 4_000_000, 5_000_000),
        ("second", 5_000_000, 6_000_000),
    ]


def test_probe_parsing_normalizes_container_start_and_inspects_streams() -> None:
    result = _parse_probe(
        {
            "format": {"start_time": "2.0", "duration": "5.0"},
            "streams": [
                {
                    "index": 0,
                    "codec_type": "audio",
                    "codec_name": "pcm_s16le",
                    "sample_rate": "48000",
                    "channels": 1,
                    "start_time": "2.0",
                    "avg_frame_rate": "30/1",
                    "r_frame_rate": "30/1",
                    "nb_frames": "90",
                    "duration": "3.0",
                }
            ],
        },
        media_path=Path("fixture.mka"),
    )
    assert result.duration_us == 3_000_000
    assert result.timestamp_origin_us == 2_000_000
    assert result.audio_streams[0].stream_index == 0
    assert result.video_streams == []


@pytest.mark.parametrize(
    ("timestamps", "expected"),
    [([0, 20, 40, 60], True), ([0, 20, 39, 59], False), ([0, 40, 80, 120], False)],
)
def test_cfr_validation_matches_pts_step_to_rate_and_timebase(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, timestamps: list[int], expected: bool
) -> None:
    media = tmp_path / "frames.mp4"
    media.write_bytes(b"placeholder")
    monkeypatch.setattr(ffprobe_module, "resolve_executable", lambda _name: "ffprobe")
    payload = json.dumps(
        {"frames": [{"best_effort_timestamp": str(value)} for value in timestamps]}
    ).encode()
    monkeypatch.setattr(
        ffprobe_module,
        "run_bounded_command",
        lambda *_args, **_kwargs: CommandResult(0, payload, "", (), 0.01),
    )
    assert (
        ffprobe_module.has_constant_video_frame_timing(
            media,
            expected_frame_rate=Decimal("30"),
            timebase="1/600",
        )
        is expected
    )


def test_audio_stream_selection_requires_explicit_choice_when_ambiguous() -> None:
    probe = MediaProbeResult(
        media_path="fixture.wav",
        duration_us=1_000_000,
        audio_streams=[
            AudioStream(stream_index=1, codec="pcm_s16le", sample_rate=48000, channels=1),
            AudioStream(stream_index=2, codec="pcm_s16le", sample_rate=48000, channels=2),
        ],
    )
    with pytest.raises(AmbiguousAudioStreamError):
        select_audio_stream(probe)
    assert select_audio_stream(probe, 2).stream_index == 2
