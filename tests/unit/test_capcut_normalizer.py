from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest
from tests.helpers.capcut import FIXTURE_PROJECT, read_json

from video_editor.core.errors import ProjectIntegrityError
from video_editor.integrations.capcut.normalizer import normalize_project


@pytest.fixture
def draft() -> dict:
    return read_json(FIXTURE_PROJECT / "draft_content.json")


def test_normalizes_generic_timeline_and_editor_reported_media(tmp_path: Path, draft: dict) -> None:
    result = normalize_project(draft, tmp_path)

    assert result.timeline.duration_us == 3_000_000
    assert result.timeline.segment_count == 1
    assert result.timeline.frame_rate == 30
    segment = result.timeline.tracks[0].segments[0]
    assert segment.source_start_us == 0
    assert segment.source_duration_us == 3_000_000
    assert segment.timeline_start_us == 0
    assert segment.timeline_duration_us == 3_000_000
    assert result.media_assets[0].metadata_source == "editor_reported"
    assert result.media_assets[0].exists is False
    assert result.preliminary_silence_status == "BLOCKED"
    assert any("missing or unavailable" in blocker for blocker in result.blockers)


def test_normalizes_trimmed_source_independently_from_timeline_position(
    tmp_path: Path, draft: dict
) -> None:
    segment = draft["tracks"][0]["segments"][0]
    segment["source_timerange"] = {"start": 1_000_000, "duration": 2_000_000}
    segment["target_timerange"] = {"start": 500_000, "duration": 2_000_000}
    draft["duration"] = 2_500_000

    result = normalize_project(draft, tmp_path)
    normalized = result.timeline.tracks[0].segments[0]

    assert normalized.source_start_us == 1_000_000
    assert normalized.source_duration_us == 2_000_000
    assert normalized.timeline_start_us == 500_000
    assert normalized.timeline_duration_us == 2_000_000
    feature = next(item for item in result.features if item.feature == "trimmed_source_intervals")
    assert feature.status == "DETECTED"


def test_reports_gaps_and_overlaps_without_mutating_segments(tmp_path: Path, draft: dict) -> None:
    second = deepcopy(draft["tracks"][0]["segments"][0])
    second["id"] = "segment-002"
    second["source_timerange"] = {"start": 1_000_000, "duration": 1_000_000}
    second["target_timerange"] = {"start": 4_000_000, "duration": 1_000_000}
    draft["tracks"][0]["segments"].append(second)
    draft["duration"] = 5_000_000

    gap_result = normalize_project(draft, tmp_path)
    assert any("gap" in warning for warning in gap_result.warnings)
    assert gap_result.timeline.tracks[0].segments[1].timeline_start_us == 4_000_000

    second["target_timerange"]["start"] = 2_000_000
    overlap_result = normalize_project(draft, tmp_path)
    assert any("overlap" in warning for warning in overlap_result.warnings)
    assert overlap_result.timeline.tracks[0].segments[1].timeline_start_us == 2_000_000


@pytest.mark.parametrize("speed", [2.0, None])
def test_non_normal_or_unknown_speed_blocks_preliminary_profile(
    tmp_path: Path, draft: dict, speed: float | None
) -> None:
    if speed is None:
        draft["tracks"][0]["segments"][0].pop("speed")
    else:
        draft["tracks"][0]["segments"][0]["speed"] = speed

    result = normalize_project(draft, tmp_path)

    assert result.preliminary_silence_status == "BLOCKED"
    assert any(item.feature == "playback_speed_changes" for item in result.features)
    assert result.timeline.tracks[0].segments[0].playback_speed is None if speed is None else True


def test_keeps_unknown_track_and_marks_profile_blocked(tmp_path: Path, draft: dict) -> None:
    extra = {"id": "track-unknown", "type": "mystery", "segments": []}
    draft["tracks"].append(extra)

    result = normalize_project(draft, tmp_path)

    assert len(result.timeline.tracks) == 2
    assert result.timeline.tracks[1].track_type == "mystery"
    assert any(
        item.feature == "unknown_track_types" and item.status == "DETECTED"
        for item in result.features
    )
    assert any("not covered by the observed schema" in blocker for blocker in result.blockers)


def test_missing_media_is_explicit_and_does_not_drop_asset(tmp_path: Path, draft: dict) -> None:
    draft["materials"]["videos"][0]["path"] = "missing.bin"

    result = normalize_project(draft, tmp_path)

    assert len(result.media_assets) == 1
    assert result.media_assets[0].exists is False
    assert any("missing" in blocker for blocker in result.blockers)


def test_relative_media_path_escape_is_rejected(tmp_path: Path, draft: dict) -> None:
    draft["materials"]["videos"][0]["path"] = "../private.bin"

    result = normalize_project(draft, tmp_path / "project")

    assert result.media_assets[0].file_path is None
    assert result.media_assets[0].exists is None
    assert any("escapes the project directory" in warning for warning in result.warnings)


def test_missing_material_reference_is_reported(tmp_path: Path, draft: dict) -> None:
    draft["tracks"][0]["segments"][0]["material_id"] = "unknown-material"

    result = normalize_project(draft, tmp_path)

    assert result.timeline.tracks[0].segments[0].asset_id == "unknown-material"
    assert any("unresolved media reference" in blocker for blocker in result.blockers)


def test_duplicate_segment_ids_are_reported(tmp_path: Path, draft: dict) -> None:
    second = deepcopy(draft["tracks"][0]["segments"][0])
    second["target_timerange"] = {"start": 3_000_000, "duration": 3_000_000}
    second["source_timerange"] = {"start": 0, "duration": 3_000_000}
    draft["tracks"][0]["segments"].append(second)
    draft["duration"] = 6_000_000

    result = normalize_project(draft, tmp_path)

    assert any("Duplicate segment ID" in warning for warning in result.warnings)
    assert any("not unique" in blocker for blocker in result.blockers)


def test_duplicate_track_ids_and_multiple_video_tracks_are_reported(
    tmp_path: Path, draft: dict
) -> None:
    extra = deepcopy(draft["tracks"][0])
    extra["id"] = "track-002"
    extra["type"] = "video"
    draft["tracks"].append(extra)

    result = normalize_project(draft, tmp_path)

    assert any("Multiple video tracks" in blocker for blocker in result.blockers)


def test_detects_text_effects_transitions_and_keyframes(tmp_path: Path, draft: dict) -> None:
    draft["materials"]["texts"] = [{"id": "text-1", "type": "text"}]
    draft["materials"]["video_effects"] = [{"id": "effect-1"}]
    draft["materials"]["transitions"] = [{"id": "transition-1"}]
    draft["keyframes"] = [{"id": "keyframe-1"}]

    result = normalize_project(draft, tmp_path)
    feature_status = {feature.feature: feature.status for feature in result.features}

    assert feature_status["captions_or_text"] == "DETECTED"
    assert feature_status["effects"] == "DETECTED"
    assert feature_status["transitions"] == "DETECTED"
    assert feature_status["keyframes"] == "DETECTED"
    assert result.preliminary_silence_status == "BLOCKED"


def test_unsupported_audio_track_blocks_initial_profile(tmp_path: Path, draft: dict) -> None:
    draft["tracks"].append({"id": "audio-track-1", "type": "audio", "segments": []})

    result = normalize_project(draft, tmp_path)

    assert any("Separate audio tracks" in blocker for blocker in result.blockers)
    assert any(
        item.feature == "audio_tracks" and item.status == "DETECTED" for item in result.features
    )


@pytest.mark.parametrize(
    "mutate",
    [
        lambda draft: draft["tracks"][0]["segments"][0]["source_timerange"].update(start=-1),
        lambda draft: draft["tracks"][0]["segments"][0]["target_timerange"].update(duration=0),
        lambda draft: draft["tracks"][0]["segments"][0]["source_timerange"].update(start=1.5),
        lambda draft: draft["tracks"][0]["segments"][0].update(speed=-1),
        lambda draft: draft.update(fps=0),
        lambda draft: draft["tracks"][0].update(segments=None),
    ],
)
def test_invalid_temporal_or_track_values_raise_controlled_integrity_error(
    tmp_path: Path, draft: dict, mutate
) -> None:
    mutate(draft)

    with pytest.raises(ProjectIntegrityError):
        normalize_project(draft, tmp_path)


def test_conflicting_duplicate_material_ids_are_rejected(tmp_path: Path, draft: dict) -> None:
    duplicate = deepcopy(draft["materials"]["videos"][0])
    duplicate["path"] = "different.bin"
    draft["materials"]["videos"].append(duplicate)

    with pytest.raises(ProjectIntegrityError, match="conflicting asset definitions"):
        normalize_project(draft, tmp_path)


def test_missing_speed_and_material_groups_remain_unverified(tmp_path: Path, draft: dict) -> None:
    draft["tracks"][0]["segments"][0].pop("speed")
    draft["materials"]["texts"] = None

    result = normalize_project(draft, tmp_path)
    statuses = {feature.feature: feature.status for feature in result.features}

    assert statuses["playback_speed_changes"] == "DETECTED"
    assert statuses["unknown_material_groups"] == "DETECTED"


def test_segment_beyond_project_duration_is_reported(tmp_path: Path, draft: dict) -> None:
    draft["tracks"][0]["segments"][0]["target_timerange"]["duration"] = 4_000_000

    result = normalize_project(draft, tmp_path)

    assert any("extends beyond" in warning for warning in result.warnings)
    assert any("exceed the reported" in blocker for blocker in result.blockers)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda draft: draft.update(materials=[]),
        lambda draft: draft.update(tracks={}),
        lambda draft: draft.update(fps="NaN"),
        lambda draft: draft["materials"].update(videos=[None]),
        lambda draft: draft["materials"]["videos"][0].update(duration=-1),
    ],
)
def test_invalid_container_numeric_and_material_values_are_rejected(
    tmp_path: Path, draft: dict, mutate
) -> None:
    mutate(draft)

    with pytest.raises(ProjectIntegrityError):
        normalize_project(draft, tmp_path)


def test_duplicate_track_identity_is_warned_and_blocked(tmp_path: Path, draft: dict) -> None:
    duplicate = deepcopy(draft["tracks"][0])
    duplicate["segments"] = []
    draft["tracks"].append(duplicate)

    result = normalize_project(draft, tmp_path)

    assert any("Duplicate track ID" in warning for warning in result.warnings)
    assert any("Track ID" in blocker and "not unique" in blocker for blocker in result.blockers)


def test_metadata_without_asset_id_and_media_path_is_preserved_as_unknown(
    tmp_path: Path, draft: dict
) -> None:
    draft["materials"]["videos"][0].pop("id")
    draft["materials"]["audios"] = [
        {"id": "audio-1", "path": "", "duration": 1_000_000, "width": []}
    ]

    result = normalize_project(draft, tmp_path)

    assert len(result.media_assets) == 1
    assert result.media_assets[0].exists is None
    assert any("no stable ID" in warning for warning in result.warnings)
    assert any("no supported file path" in warning for warning in result.warnings)


def test_malformed_resolution_is_ignored_and_unknown_audio_metadata_blocks(
    tmp_path: Path, draft: dict
) -> None:
    draft["canvas_config"] = {"width": True, "height": 1080}
    draft["materials"]["videos"][0]["has_audio"] = False

    result = normalize_project(draft, tmp_path)

    assert result.timeline.resolution is None
    assert any("does not report embedded audio" in blocker for blocker in result.blockers)
