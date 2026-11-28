from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from video_editor.core.models.capabilities import CapabilityReport, CapabilityResult
from video_editor.core.models.media import MediaAsset
from video_editor.core.models.project import ProjectReference, ProjectSelector
from video_editor.core.models.timeline import TimelineSegment, TimelineSnapshot, TimelineTrack


def test_project_reference_requires_absolute_path_and_serializes(tmp_path: Path) -> None:
    reference = ProjectReference(
        editor="CapCut Desktop",
        project_id="project-01",
        project_name="Vídeo demo",
        project_path=tmp_path / "draft",
    )

    serialized = reference.model_dump_json()

    assert '"project_id":"project-01"' in serialized
    assert str(tmp_path / "draft").replace("\\", "\\\\") in serialized


def test_project_reference_rejects_relative_path() -> None:
    with pytest.raises(ValidationError, match="absolute"):
        ProjectReference(editor="CapCut Desktop", project_path=Path("relative"))


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"project_name": "name", "project_id": "id"},
        {
            "project_name": "",
        },
        {
            "project_id": "  ",
        },
    ],
)
def test_project_selector_requires_exactly_one_nonempty_value(values: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        ProjectSelector(**values)


@pytest.mark.parametrize(
    "selector",
    [
        ProjectSelector(project_name="Synthetic Single Clip"),
        ProjectSelector(project_id="synthetic-project-001"),
        ProjectSelector(project_path=Path("C:/synthetic/project")),
    ],
)
def test_project_selector_accepts_each_supported_selector(selector: ProjectSelector) -> None:
    assert (
        sum(
            value is not None
            for value in (selector.project_name, selector.project_id, selector.project_path)
        )
        == 1
    )


def test_timeline_segment_uses_integer_microsecond_coordinates() -> None:
    segment = TimelineSegment(
        segment_id="segment-1",
        track_id="track-1",
        asset_id="asset-1",
        source_start_us=1_000_000,
        source_duration_us=2_000_000,
        timeline_start_us=500_000,
        timeline_duration_us=2_000_000,
        playback_speed="1.25",
    )

    payload = segment.model_dump(mode="json")

    assert payload["source_start_us"] == 1_000_000
    assert payload["timeline_start_us"] == 500_000
    assert payload["playback_speed"] == "1.25"


@pytest.mark.parametrize(
    "field,value",
    [
        ("source_start_us", -1),
        ("source_duration_us", 0),
        ("timeline_start_us", -1),
        ("timeline_duration_us", 0),
    ],
)
def test_timeline_segment_rejects_invalid_coordinates(field: str, value: int) -> None:
    values = {
        "segment_id": "segment-1",
        "track_id": "track-1",
        "source_start_us": 0,
        "source_duration_us": 1,
        "timeline_start_us": 0,
        "timeline_duration_us": 1,
    }
    values[field] = value

    with pytest.raises(ValidationError):
        TimelineSegment(**values)


def test_track_and_snapshot_validate_segment_counts() -> None:
    segment = TimelineSegment(
        segment_id="segment-1",
        track_id="track-1",
        source_start_us=0,
        source_duration_us=100,
        timeline_start_us=0,
        timeline_duration_us=100,
    )
    with pytest.raises(ValidationError, match="segment_count"):
        TimelineTrack(track_id="track-1", track_type="video", segment_count=0, segments=[segment])
    track = TimelineTrack(
        track_id="track-1", track_type="video", segment_count=1, segments=[segment]
    )
    with pytest.raises(ValidationError, match="segment_count"):
        TimelineSnapshot(duration_us=100, tracks=[track], segment_count=0)


def test_media_asset_reports_editor_metadata_source(tmp_path: Path) -> None:
    asset = MediaAsset(
        asset_id="asset-1",
        media_type="video",
        file_path=tmp_path / "clip.bin",
        exists=False,
        duration_us=1_000_000,
        source_metadata={"has_audio": True},
    )

    assert asset.metadata_source == "editor_reported"
    assert asset.exists is False
    assert asset.model_dump(mode="json")["source_metadata"]["has_audio"] is True


def test_capability_report_has_reasoned_states() -> None:
    report = CapabilityReport(
        editor="CapCut Desktop",
        capabilities=[
            CapabilityResult(
                capability_name="write_project",
                status="NOT_IMPLEMENTED",
                reason="TASK-002 is read-only.",
                constraints=["No project file writes."],
            )
        ],
    )

    assert report.capabilities[0].status == "NOT_IMPLEMENTED"
    assert report.model_dump(mode="json")["capabilities"][0]["constraints"] == [
        "No project file writes."
    ]
