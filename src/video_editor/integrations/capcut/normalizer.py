"""Pure normalization from the observed CapCut draft schema to generic models."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from video_editor.core.errors import ProjectIntegrityError
from video_editor.core.models.media import MediaAsset
from video_editor.core.models.project import DetectedFeature
from video_editor.core.models.timeline import TimelineSegment, TimelineSnapshot, TimelineTrack

MEDIA_GROUP_TYPES = {
    "videos": "video",
    "audios": "audio",
    "images": "image",
    "texts": "text",
}
VOLATILE_TRACK_TYPES = {"video", "audio", "text", "caption", "effect", "transition"}


@dataclass(frozen=True)
class NormalizationResult:
    timeline: TimelineSnapshot
    media_assets: tuple[MediaAsset, ...]
    features: tuple[DetectedFeature, ...]
    warnings: tuple[str, ...]
    blockers: tuple[str, ...]
    preliminary_silence_status: str


def _required_mapping(value: object, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ProjectIntegrityError(f"{label} must be an object in the supported project schema.")
    return value


def _integer(value: object, label: str, *, minimum: int = 0) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ProjectIntegrityError(
            f"{label} must be an integer greater than or equal to {minimum}."
        )
    return value


def _decimal(value: object, label: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ProjectIntegrityError(f"{label} must be a finite numeric value.")
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ProjectIntegrityError(f"{label} must be a finite numeric value.") from exc
    if not number.is_finite():
        raise ProjectIntegrityError(f"{label} must be a finite numeric value.")
    return number


def _media_path(
    raw_path: object, project_path: Path
) -> tuple[Path | None, bool | None, str | None]:
    if not isinstance(raw_path, str) or not raw_path.strip():
        return None, None, "Media has no supported file path reference."
    try:
        candidate = Path(raw_path.strip())
        untrusted_path = candidate if candidate.is_absolute() else project_path / candidate
        for parent in (untrusted_path, *untrusted_path.parents):
            if parent.is_symlink():
                return (
                    untrusted_path.resolve(strict=False),
                    None,
                    "Media existence was not checked because its path uses a symbolic link.",
                )
        resolved = untrusted_path.resolve(strict=False)
        if not candidate.is_absolute():
            try:
                resolved.relative_to(project_path.resolve(strict=False))
            except ValueError:
                return (
                    None,
                    None,
                    "Relative media path escapes the project directory and was rejected.",
                )
        exists = resolved.is_file()
    except (OSError, RuntimeError, ValueError):
        return None, None, "Media path could not be resolved safely."
    return resolved, exists, None if exists else "Referenced media file is missing or unavailable."


def _parse_media_assets(
    materials: dict[str, Any], project_path: Path, warnings: list[str]
) -> tuple[dict[str, MediaAsset], set[str]]:
    assets: dict[str, MediaAsset] = {}
    populated_groups: set[str] = set()
    for group, media_type in MEDIA_GROUP_TYPES.items():
        rows = materials.get(group, [])
        if not isinstance(rows, list):
            warnings.append(f"Material group {group!r} has an unsupported structure.")
            continue
        if rows:
            populated_groups.add(group)
        for index, row_value in enumerate(rows):
            row = _required_mapping(row_value, f"materials.{group}[{index}]")
            asset_id_value = row.get("id")
            if not isinstance(asset_id_value, str) or not asset_id_value.strip():
                warnings.append(
                    f"Material in {group!r} has no stable ID and was not linked to segments."
                )
                continue
            asset_id = asset_id_value.strip()
            path, exists, path_warning = _media_path(row.get("path"), project_path)
            if path_warning:
                warnings.append(f"Asset {asset_id}: {path_warning}")
            duration: int | None = None
            if row.get("duration") is not None:
                duration = _integer(row["duration"], f"materials.{group}[{index}].duration")
            metadata: dict[str, Any] = {
                "source_group": group,
                "editor_reported_type": row.get("type"),
            }
            for field in ("has_audio", "width", "height", "category_name"):
                item = row.get(field)
                if isinstance(item, (str, int, float, bool)) or item is None:
                    metadata[field] = item
            asset = MediaAsset(
                asset_id=asset_id,
                media_type=media_type,
                file_path=path,
                exists=exists,
                duration_us=duration,
                source_metadata=metadata,
            )
            previous = assets.get(asset_id)
            if previous is not None and previous != asset:
                raise ProjectIntegrityError(
                    f"Material ID {asset_id} maps to conflicting asset definitions."
                )
            else:
                assets[asset_id] = asset
    return assets, populated_groups


def _feature(
    name: str, detected: bool | None, present_reason: str, absent_reason: str
) -> DetectedFeature:
    if detected is None:
        return DetectedFeature(feature=name, status="NOT_VERIFIED", reason=absent_reason)
    return DetectedFeature(
        feature=name,
        status="DETECTED" if detected else "NOT_DETECTED",
        reason=present_reason if detected else absent_reason,
    )


def _track_intervals(tracks: list[TimelineTrack], warnings: list[str]) -> None:
    for track in tracks:
        segments = sorted(
            track.segments, key=lambda item: (item.timeline_start_us, item.segment_id)
        )
        for previous, current in zip(segments, segments[1:], strict=False):
            previous_end = previous.timeline_start_us + previous.timeline_duration_us
            if current.timeline_start_us > previous_end:
                warnings.append(
                    f"Track {track.track_id} contains a timeline gap of "
                    f"{current.timeline_start_us - previous_end} microseconds."
                )
            elif current.timeline_start_us < previous_end:
                warnings.append(
                    f"Track {track.track_id} contains an overlap of "
                    f"{previous_end - current.timeline_start_us} microseconds."
                )


def normalize_project(draft: dict[str, Any], project_path: Path) -> NormalizationResult:
    """Convert validated CapCut fields into editor-neutral timeline and asset models."""
    warnings: list[str] = []
    blockers: list[str] = []
    materials = _required_mapping(draft.get("materials"), "materials")
    raw_tracks = draft.get("tracks")
    if not isinstance(raw_tracks, list):
        raise ProjectIntegrityError("tracks must be a list in the supported project schema.")
    assets, populated_groups = _parse_media_assets(materials, project_path, warnings)
    tracks: list[TimelineTrack] = []
    all_segment_ids: set[str] = set()
    all_track_ids: set[str] = set()
    video_types: set[str] = set()
    unknown_track_present = False
    unsupported_speed = False
    duplicate_segments = False
    missing_references = False
    embedded_audio = False

    for track_index, raw_track_value in enumerate(raw_tracks):
        raw_track = _required_mapping(raw_track_value, f"tracks[{track_index}]")
        track_id_value = raw_track.get("id")
        track_id = (
            track_id_value.strip()
            if isinstance(track_id_value, str) and track_id_value.strip()
            else f"unidentified-track-{track_index}"
        )
        track_type_value = raw_track.get("type")
        track_type = (
            track_type_value.casefold()
            if isinstance(track_type_value, str) and track_type_value.strip()
            else "unknown"
        )
        if track_type == "video":
            video_types.add(track_id)
        if track_type not in VOLATILE_TRACK_TYPES:
            unknown_track_present = True
            warnings.append(
                f"Track {track_id} has unrecognized CapCut type {track_type!r}; "
                "it was retained as unknown."
            )
            blockers.append(
                f"Track type {track_type!r} is not covered by the observed schema handler."
            )
        if track_id_value is None:
            warnings.append(
                f"Track at index {track_index} has no stable ID; a diagnostic ID was assigned."
            )
        if track_id in all_track_ids:
            warnings.append(f"Duplicate track ID {track_id} was found.")
            blockers.append(f"Track ID {track_id} is not unique.")
        all_track_ids.add(track_id)

        raw_segments = raw_track.get("segments")
        if not isinstance(raw_segments, list):
            raise ProjectIntegrityError(f"Track {track_id} segments must be a list.")
        segments: list[TimelineSegment] = []
        for segment_index, raw_segment_value in enumerate(raw_segments):
            raw_segment = _required_mapping(
                raw_segment_value, f"tracks[{track_index}].segments[{segment_index}]"
            )
            segment_id_value = raw_segment.get("id")
            segment_id = (
                segment_id_value.strip()
                if isinstance(segment_id_value, str) and segment_id_value.strip()
                else f"unidentified-segment-{track_index}-{segment_index}"
            )
            if segment_id in all_segment_ids:
                duplicate_segments = True
                warnings.append(f"Duplicate segment ID {segment_id} was found.")
                blockers.append(f"Segment ID {segment_id} is not unique.")
            all_segment_ids.add(segment_id)
            if segment_id_value is None:
                warnings.append(f"Segment at index {segment_index} on {track_id} has no stable ID.")

            source_range = _required_mapping(
                raw_segment.get("source_timerange"), f"segment {segment_id} source_timerange"
            )
            target_range = _required_mapping(
                raw_segment.get("target_timerange"), f"segment {segment_id} target_timerange"
            )
            source_start = _integer(source_range.get("start"), f"segment {segment_id} source start")
            source_duration = _integer(
                source_range.get("duration"), f"segment {segment_id} source duration", minimum=1
            )
            target_start = _integer(target_range.get("start"), f"segment {segment_id} target start")
            target_duration = _integer(
                target_range.get("duration"), f"segment {segment_id} target duration", minimum=1
            )

            asset_id_value = raw_segment.get("material_id")
            asset_id = asset_id_value.strip() if isinstance(asset_id_value, str) else None
            if not asset_id or asset_id not in assets:
                missing_references = True
                warnings.append(
                    f"Segment {segment_id} references missing or unidentified material {asset_id}."
                )
                blockers.append(f"Segment {segment_id} has an unresolved media reference.")
            speed_value = raw_segment.get("speed")
            speed = (
                _decimal(speed_value, f"segment {segment_id} speed")
                if speed_value is not None
                else None
            )
            segment_warnings: list[str] = []
            if speed is None:
                unsupported_speed = True
                segment_warnings.append(
                    "Playback speed was not present in the observed segment fields."
                )
                blockers.append(f"Playback speed for segment {segment_id} is unknown.")
            elif speed <= 0:
                raise ProjectIntegrityError(f"Segment {segment_id} speed must be positive.")
            elif speed != Decimal("1"):
                unsupported_speed = True
                segment_warnings.append(
                    "Non-1x playback is present and not eligible for simple editing."
                )
                blockers.append(f"Segment {segment_id} uses a playback speed other than 1x.")

            if source_duration != target_duration:
                segment_warnings.append(
                    "Source interval duration differs from timeline placement duration."
                )
            if source_start > 0:
                segment_warnings.append(
                    "The source interval begins after the start of its media asset."
                )
            segments.append(
                TimelineSegment(
                    segment_id=segment_id,
                    track_id=track_id,
                    asset_id=asset_id,
                    source_start_us=source_start,
                    source_duration_us=source_duration,
                    timeline_start_us=target_start,
                    timeline_duration_us=target_duration,
                    playback_speed=speed,
                    segment_type=track_type,
                    warnings=segment_warnings,
                )
            )

        tracks.append(
            TimelineTrack(
                track_id=track_id,
                track_type=track_type,
                source_type=track_type_value if isinstance(track_type_value, str) else None,
                segment_count=len(segments),
                segments=segments,
            )
        )

    if len(video_types) > 1:
        blockers.append("Multiple video tracks are outside the initial silence-removal profile.")
    if duplicate_segments:
        blockers.append("Duplicate segment identifiers prevent reliable editing eligibility.")
    if missing_references:
        blockers.append("One or more timeline segments have unresolved material references.")

    _track_intervals(tracks, warnings)
    duration = _integer(draft.get("duration"), "timeline duration")
    max_end = max(
        (
            segment.timeline_start_us + segment.timeline_duration_us
            for track in tracks
            for segment in track.segments
        ),
        default=0,
    )
    if max_end > duration:
        warnings.append(
            "At least one segment extends beyond the editor-reported timeline duration."
        )
        blockers.append("Timeline segment boundaries exceed the reported project duration.")

    frame_rate = (
        _decimal(draft["fps"], "project frame rate") if draft.get("fps") is not None else None
    )
    if frame_rate is not None and frame_rate <= 0:
        raise ProjectIntegrityError("Project frame rate must be positive.")
    canvas = draft.get("canvas_config")
    resolution = None
    if isinstance(canvas, dict):
        width, height = canvas.get("width"), canvas.get("height")
        if (
            isinstance(width, int)
            and not isinstance(width, bool)
            and isinstance(height, int)
            and not isinstance(height, bool)
        ):
            if width > 0 and height > 0:
                resolution = {"width": width, "height": height}

    timeline = TimelineSnapshot(
        duration_us=duration,
        tracks=tracks,
        segment_count=sum(track.segment_count for track in tracks),
        frame_rate=frame_rate,
        resolution=resolution,
        warnings=list(warnings),
        source_metadata={"time_unit": "microseconds", "duration_source": "editor_reported"},
    )
    media_assets = tuple(assets.values())
    video_assets = [asset for asset in media_assets if asset.media_type == "video"]
    embedded_audio = any(asset.source_metadata.get("has_audio") is True for asset in video_assets)
    all_assets_exist = all(asset.exists is True for asset in media_assets)
    if len(video_assets) != 1:
        blockers.append("The initial profile requires exactly one video source asset.")
    if any(track.track_type == "audio" for track in tracks):
        blockers.append("Separate audio tracks are outside the initial profile.")
    if not embedded_audio:
        blockers.append("The referenced video asset does not report embedded audio.")
    if any(asset.exists is False for asset in media_assets):
        blockers.append("One or more referenced media files are missing or unavailable.")
    if any(asset.exists is None for asset in media_assets):
        blockers.append("Media availability could not be fully verified.")

    text_present = "texts" in populated_groups or any(
        track.track_type in {"text", "caption"} for track in tracks
    )
    effect_present = any(
        materials.get(group)
        for group in ("effects", "video_effects", "audio_effects", "plugin_effects")
    ) or any(track.track_type == "effect" for track in tracks)
    transition_present = bool(materials.get("transitions")) or any(
        track.track_type == "transition" for track in tracks
    )
    keyframes_present = bool(draft.get("keyframes")) or any(
        segment_value.get("keyframe_refs")
        for track_value in raw_tracks
        if isinstance(track_value, dict)
        for segment_value in track_value.get("segments", [])
        if isinstance(segment_value, dict)
    )
    unknown_media_structure = any(
        not isinstance(materials.get(group, []), list) for group in MEDIA_GROUP_TYPES
    )
    features = (
        _feature(
            "single_video_track",
            len(video_types) == 1,
            "Exactly one video track is present.",
            "The project does not have exactly one video track.",
        ),
        _feature(
            "multiple_video_tracks",
            len(video_types) > 1,
            "Multiple video tracks are present.",
            "Multiple video tracks were not detected.",
        ),
        _feature(
            "audio_tracks",
            any(track.track_type == "audio" for track in tracks),
            "An audio track is present.",
            "No separate audio track was detected.",
        ),
        _feature(
            "embedded_audio",
            embedded_audio,
            "A video material reports embedded audio.",
            "Embedded audio is not reported by the referenced video material.",
        ),
        _feature(
            "external_audio_references",
            "audios" in populated_groups,
            "External audio materials are present.",
            "No external audio material was detected in the observed material list.",
        ),
        _feature(
            "multiple_segments",
            sum(track.segment_count for track in tracks) > 1,
            "Multiple segments are present.",
            "A single segment or an empty timeline is present.",
        ),
        _feature(
            "multiple_media_assets",
            len(media_assets) > 1,
            "Multiple media assets are referenced.",
            "Only one or zero media assets are represented.",
        ),
        _feature(
            "trimmed_source_intervals",
            any(
                segment.source_start_us > 0
                or (
                    (asset := assets.get(segment.asset_id or "")) is not None
                    and asset.duration_us is not None
                    and segment.source_duration_us < asset.duration_us
                )
                for track in tracks
                for segment in track.segments
            ),
            "At least one segment uses a trimmed source interval.",
            "No trim was detected from the supported interval fields.",
        ),
        _feature(
            "playback_speed_changes",
            unsupported_speed,
            "A speed is unknown or differs from 1x.",
            "All segment speed fields report 1x.",
        ),
        _feature(
            "captions_or_text",
            text_present,
            "Text or caption material is present.",
            "No text or caption material was detected in the observed groups.",
        ),
        _feature(
            "effects",
            effect_present,
            "An effect structure is present.",
            "No effect structure was detected in the observed groups.",
        ),
        _feature(
            "transitions",
            transition_present,
            "A transition structure is present.",
            "No transition structure was detected in the observed groups.",
        ),
        _feature(
            "keyframes",
            keyframes_present,
            "Keyframe data is present.",
            "No keyframe data was detected in the supported fields.",
        ),
        _feature(
            "unknown_track_types",
            unknown_track_present,
            "An unrecognized track type is present.",
            "All track types use recognized labels.",
        ),
        _feature(
            "unknown_material_groups",
            unknown_media_structure,
            "A media material group has an unknown shape.",
            "The supported media material lists have recognized shapes.",
        ),
    )

    if text_present:
        blockers.append("Text and caption editing is outside the initial silence-removal profile.")
    if effect_present:
        blockers.append("Effects are present and are not supported by the initial profile.")
    if transition_present:
        blockers.append("Transitions are present and are not supported by the initial profile.")
    eligible = (
        len(video_types) == 1
        and len(video_assets) == 1
        and embedded_audio
        and not unsupported_speed
        and not text_present
        and not effect_present
        and not transition_present
        and not unknown_track_present
        and not missing_references
        and not duplicate_segments
        and all_assets_exist
        and not blockers
    )
    preliminary_status = "PRELIMINARILY_ELIGIBLE" if eligible else "BLOCKED"
    return NormalizationResult(
        timeline=timeline,
        media_assets=media_assets,
        features=features,
        warnings=tuple(dict.fromkeys(warnings)),
        blockers=tuple(dict.fromkeys(blockers)),
        preliminary_silence_status=preliminary_status,
    )


def mirror_signature(draft: dict[str, Any]) -> tuple[Any, ...]:
    """Fields required to agree between root and nested timeline copies."""
    tracks = draft.get("tracks")
    if not isinstance(tracks, list):
        raise ProjectIntegrityError("Timeline mirrors must both contain a track list.")
    signature: list[Any] = [draft.get("id"), draft.get("duration")]
    for track_value in tracks:
        track = _required_mapping(track_value, "timeline track")
        segments = track.get("segments")
        if not isinstance(segments, list):
            raise ProjectIntegrityError("Timeline mirror contains an invalid segments list.")
        signature.append((track.get("id"), track.get("type")))
        for segment_value in segments:
            segment = _required_mapping(segment_value, "timeline segment")
            source = _required_mapping(segment.get("source_timerange"), "source_timerange")
            target = _required_mapping(segment.get("target_timerange"), "target_timerange")
            signature.append(
                (
                    segment.get("id"),
                    segment.get("material_id"),
                    source.get("start"),
                    source.get("duration"),
                    target.get("start"),
                    target.get("duration"),
                    segment.get("speed"),
                )
            )
    return tuple(signature)
