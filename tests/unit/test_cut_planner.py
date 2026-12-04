from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from video_editor.core.models.audio import (
    AudioStream,
    MediaProbeResult,
    SilenceAnalysisResult,
    SilenceDetectionConfig,
    TimelineSilenceInterval,
    VideoStream,
)
from video_editor.core.models.capabilities import CapabilityReport
from video_editor.core.models.editing import MediaIdentity, RemoveInterval
from video_editor.core.models.media import MediaAsset
from video_editor.core.models.project import ProjectCompatibility, ProjectReference, ProjectSnapshot
from video_editor.core.models.timeline import TimelineSegment, TimelineSnapshot, TimelineTrack
from video_editor.editing.cut_planner import create_cut_plan, plan_silence_intervals


def test_cut_plan_maps_timeline_cut_to_existing_source_segment(tmp_path: Path) -> None:
    media = tmp_path / "source.mp4"
    media.write_bytes(b"synthetic-media")
    stat = media.stat()
    first = TimelineSegment(
        segment_id="first",
        track_id="video-1",
        asset_id="asset-1",
        source_start_us=10_000_000,
        source_duration_us=10_000_000,
        timeline_start_us=0,
        timeline_duration_us=10_000_000,
        playback_speed=Decimal("1"),
    )
    second = TimelineSegment(
        segment_id="second",
        track_id="video-1",
        asset_id="asset-1",
        source_start_us=35_000_000,
        source_duration_us=15_000_000,
        timeline_start_us=10_000_000,
        timeline_duration_us=15_000_000,
        playback_speed=Decimal("1"),
    )
    snapshot = ProjectSnapshot(
        editor="CapCut Desktop",
        project_reference=ProjectReference(
            editor="CapCut Desktop",
            project_id="project-1",
            project_name="disposable",
            project_path=tmp_path,
        ),
        project_fingerprint="fingerprint-1",
        timeline=TimelineSnapshot(
            duration_us=25_000_000,
            tracks=[
                TimelineTrack(
                    track_id="video-1",
                    track_type="video",
                    segment_count=2,
                    segments=[first, second],
                )
            ],
            segment_count=2,
            frame_rate=Decimal("30"),
        ),
        media_assets=[
            MediaAsset(
                asset_id="asset-1",
                media_type="video",
                file_path=media,
                exists=True,
                duration_us=60_000_000,
            )
        ],
        compatibility=ProjectCompatibility(
            metadata_read_status="AVAILABLE",
            timeline_read_status="AVAILABLE",
            schema_status="SUPPORTED",
            offline_poc_status="OFFLINE_ONLY",
        ),
        available_capabilities=CapabilityReport(editor="CapCut Desktop", capabilities=[]),
    )
    probe = MediaProbeResult(
        media_path=media,
        duration_us=60_000_000,
        video_streams=[
            VideoStream(
                stream_index=0,
                frame_rate=Decimal("30"),
                real_frame_rate=Decimal("30"),
                average_frame_rate=Decimal("30"),
                frame_count=1800,
                constant_frame_timing=True,
                timebase="1/30000",
                duration_us=60_000_000,
            )
        ],
    )

    plan = create_cut_plan(
        snapshot,
        [RemoveInterval(start_us=12_000_000, end_us=15_000_000, duration_us=3_000_000)],
        probe,
        MediaIdentity(
            canonical_path=media.resolve(),
            size_bytes=stat.st_size,
            modified_time_ns=stat.st_mtime_ns,
        ),
    )

    assert plan.expected_duration_us == 22_000_000
    assert [
        (item.source_start_us, item.source_duration_us, item.timeline_start_us)
        for item in plan.keep_segments
    ] == [
        (10_000_000, 10_000_000, 0),
        (35_000_000, 2_000_000, 10_000_000),
        (40_000_000, 10_000_000, 12_000_000),
    ]
    assert len({item.segment_id for item in plan.keep_segments}) == 3

    analysis = SilenceAnalysisResult(
        operation_id=uuid4(),
        profile="balanced",
        effective_configuration=SilenceDetectionConfig(
            threshold_db=Decimal("-40"),
            min_silence_us=500_000,
            padding_before_us=300_000,
            padding_after_us=100_000,
        ),
        media=probe,
        audio_stream=AudioStream(stream_index=0, sample_rate=48000, channels=2),
        detected_silences=[],
        total_silence_us=0,
        project_id="project-1",
        project_fingerprint="fingerprint-1",
        timeline_duration_us=25_000_000,
        timeline_silences=[
            TimelineSilenceInterval(
                asset_id="asset-1",
                segment_id="second",
                source_start_us=35_000_000,
                source_end_us=40_000_000,
                timeline_start_us=10_000_000,
                timeline_end_us=15_000_000,
                duration_us=5_000_000,
            )
        ],
        total_timeline_silence_us=5_000_000,
    )
    padded, _ = plan_silence_intervals(snapshot, analysis)
    assert (padded[0].start_us, padded[0].end_us) == (10_100_000, 14_700_000)


def test_cut_planning_blocks_unverified_frame_timing(tmp_path: Path) -> None:
    from video_editor.core.errors import ProjectIncompatibleError

    media = tmp_path / "source.mp4"
    media.write_bytes(b"synthetic-media")
    stat = media.stat()
    segment = TimelineSegment(
        segment_id="only",
        track_id="video-1",
        asset_id="asset-1",
        source_start_us=0,
        source_duration_us=10_000_000,
        timeline_start_us=0,
        timeline_duration_us=10_000_000,
        playback_speed=Decimal("1"),
    )
    snapshot = ProjectSnapshot(
        editor="CapCut Desktop",
        project_reference=ProjectReference(
            editor="CapCut Desktop", project_id="p", project_name="p", project_path=tmp_path
        ),
        project_fingerprint="f",
        timeline=TimelineSnapshot(
            duration_us=10_000_000,
            tracks=[
                TimelineTrack(track_id="v", track_type="video", segment_count=1, segments=[segment])
            ],
            segment_count=1,
            frame_rate=Decimal("30"),
        ),
        media_assets=[
            MediaAsset(asset_id="asset-1", media_type="video", file_path=media, exists=True)
        ],
        compatibility=ProjectCompatibility(
            metadata_read_status="AVAILABLE",
            timeline_read_status="AVAILABLE",
            schema_status="SUPPORTED",
            offline_poc_status="OFFLINE_ONLY",
        ),
        available_capabilities=CapabilityReport(editor="CapCut Desktop", capabilities=[]),
    )
    with pytest.raises(ProjectIncompatibleError, match="CFR metadata"):
        create_cut_plan(
            snapshot,
            [RemoveInterval(start_us=1_000_000, end_us=2_000_000, duration_us=1_000_000)],
            MediaProbeResult(
                media_path=media,
                duration_us=10_000_000,
                video_streams=[
                    VideoStream(stream_index=0, frame_rate=Decimal("30"), timebase="1/30")
                ],
            ),
            MediaIdentity(
                canonical_path=media.resolve(),
                size_bytes=stat.st_size,
                modified_time_ns=stat.st_mtime_ns,
            ),
        )
