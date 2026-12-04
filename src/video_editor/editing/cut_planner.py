"""Generic interval normalization and CutPlan construction."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
from math import ceil, floor
from pathlib import Path
from uuid import UUID, uuid4, uuid5

from video_editor.core.errors import (
    EmptyTimelineNotAllowedError,
    InvalidCutIntervalError,
    InvalidCutPlanError,
    ProjectIncompatibleError,
    RemovalLimitExceededError,
)
from video_editor.core.models.audio import MediaProbeResult, SilenceAnalysisResult
from video_editor.core.models.editing import (
    CutPlan,
    KeepSegment,
    MediaIdentity,
    RemoveInterval,
)
from video_editor.core.models.project import ProjectSnapshot
from video_editor.core.models.timeline import TimelineSegment

MICROSECONDS_PER_SECOND = 1_000_000
MIN_REMOVAL_RATIO = Decimal("0.1")
MAX_REMOVAL_RATIO = Decimal("0.7")
BOUNDARY_TOLERANCE_US = 1_000


def media_identity(path: Path) -> MediaIdentity:
    """Capture inexpensive file identity fields; do not hash large media in normal use."""
    canonical = path.resolve(strict=True)
    if not canonical.is_file():
        raise InvalidCutPlanError("Referenced media path is not a file.")
    details = canonical.stat()
    return MediaIdentity(
        canonical_path=canonical,
        size_bytes=details.st_size,
        modified_time_ns=details.st_mtime_ns,
        file_id=getattr(details, "st_ino", None),
    )


def _validate_project_timeline(snapshot: ProjectSnapshot) -> tuple[list[TimelineSegment], str, int]:
    if snapshot.compatibility.schema_status != "SUPPORTED":
        raise ProjectIncompatibleError("The project timeline schema is not supported.")
    duration = snapshot.timeline.duration_us
    if duration is None or duration <= 0:
        raise InvalidCutPlanError("A non-empty, known timeline duration is required.")
    if len(snapshot.timeline.tracks) != 1 or snapshot.timeline.tracks[0].track_type != "video":
        raise ProjectIncompatibleError("Cut planning requires exactly one video track.")
    segments = sorted(
        snapshot.timeline.tracks[0].segments,
        key=lambda item: (item.timeline_start_us, item.segment_id),
    )
    if not segments:
        raise InvalidCutPlanError("The project timeline is empty.")
    asset_ids = {segment.asset_id for segment in segments}
    if None in asset_ids or len(asset_ids) != 1:
        raise ProjectIncompatibleError("All video segments must reference one shared media asset.")
    asset_id = next(iter(asset_ids))
    if asset_id is None:
        raise ProjectIncompatibleError("Video segments must reference a stable media asset ID.")
    assets = [asset for asset in snapshot.media_assets if asset.asset_id == asset_id]
    if len(assets) != 1 or assets[0].media_type != "video":
        raise ProjectIncompatibleError("The timeline's video media reference is unsupported.")
    if assets[0].exists is not True or assets[0].file_path is None:
        raise ProjectIncompatibleError("The timeline's referenced video file must exist locally.")
    end = 0
    ids: set[str] = set()
    for segment in segments:
        if not segment.segment_id or segment.segment_id in ids:
            raise InvalidCutPlanError("Timeline segment identifiers must be unique and non-empty.")
        ids.add(segment.segment_id)
        if segment.playback_speed != Decimal("1"):
            raise ProjectIncompatibleError(
                "Only segments with a known 1x playback speed are supported."
            )
        if segment.source_duration_us != segment.timeline_duration_us:
            raise ProjectIncompatibleError(
                "Segment source and timeline durations must match at 1x."
            )
        if segment.timeline_start_us != end:
            raise ProjectIncompatibleError("Timeline gaps and overlaps are blocked for editing.")
        end = segment.timeline_start_us + segment.timeline_duration_us
    if end != duration:
        raise InvalidCutPlanError("Timeline segments do not cover the reported timeline duration.")
    return segments, asset_id, duration


def _validate_frame_rate(snapshot: ProjectSnapshot, probe: MediaProbeResult) -> Decimal:
    timeline_rate = snapshot.timeline.frame_rate
    if timeline_rate is None or len(probe.video_streams) != 1:
        raise ProjectIncompatibleError(
            "A known timeline rate and exactly one video stream are required."
        )
    stream = probe.video_streams[0]
    media_rate = stream.frame_rate
    timebase = stream.timebase
    if (
        media_rate is None
        or not timebase
        or stream.real_frame_rate is None
        or stream.average_frame_rate is None
        or stream.frame_count is None
        or stream.constant_frame_timing is not True
        or probe.duration_us is None
    ):
        raise ProjectIncompatibleError(
            "Reliable CFR metadata is unavailable; safe frame-accurate editing is blocked."
        )
    try:
        numerator, denominator = (int(part) for part in timebase.split("/", maxsplit=1))
    except (ValueError, TypeError) as exc:
        raise ProjectIncompatibleError("Media timebase is not a valid rational value.") from exc
    if numerator <= 0 or denominator <= 0:
        raise ProjectIncompatibleError("Media timebase must be positive.")
    if media_rate != timeline_rate:
        raise ProjectIncompatibleError(
            "Timeline and source video frame rates differ; safe cut alignment is unverified."
        )
    if (
        stream.real_frame_rate != stream.average_frame_rate
        or media_rate != stream.average_frame_rate
    ):
        raise ProjectIncompatibleError("Variable or ambiguous frame timing is not supported.")
    expected_frames = Fraction(probe.duration_us, MICROSECONDS_PER_SECOND) * Fraction(media_rate)
    if (
        stream.frame_count < int(expected_frames) - 1
        or stream.frame_count > int(expected_frames) + 1
    ):
        raise ProjectIncompatibleError("Frame count and duration do not establish constant timing.")
    return timeline_rate


def _merge_intervals(intervals: list[RemoveInterval]) -> list[RemoveInterval]:
    ordered = sorted(intervals, key=lambda interval: (interval.start_us, interval.end_us))
    merged: list[RemoveInterval] = []
    for current in ordered:
        if not merged or current.start_us > merged[-1].end_us:
            merged.append(current)
            continue
        previous = merged[-1]
        end = max(previous.end_us, current.end_us)
        reasons = sorted({reason for reason in (previous.reason, current.reason) if reason})
        merged[-1] = RemoveInterval(
            start_us=previous.start_us,
            end_us=end,
            duration_us=end - previous.start_us,
            reason=", ".join(reasons) or None,
            frame_start=previous.frame_start,
            frame_end=(
                max(previous.frame_end or 0, current.frame_end or 0)
                if previous.frame_end is not None and current.frame_end is not None
                else None
            ),
        )
    return merged


def _quantize_inward(
    intervals: list[RemoveInterval], frame_rate: Decimal
) -> tuple[list[RemoveInterval], list[str]]:
    rate = Fraction(frame_rate)
    warnings: list[str] = []
    result: list[RemoveInterval] = []
    for interval in intervals:
        if interval.frame_start is not None and interval.frame_end is not None:
            start_frame, end_frame = interval.frame_start, interval.frame_end
            expected_start = ceil(Fraction(start_frame * MICROSECONDS_PER_SECOND, 1) / rate)
            expected_end = floor(Fraction(end_frame * MICROSECONDS_PER_SECOND, 1) / rate)
            if interval.start_us != expected_start or interval.end_us != expected_end:
                raise InvalidCutPlanError(
                    "Stored frame boundaries do not match interval coordinates."
                )
        else:
            start_frame = ceil(Fraction(interval.start_us) * rate / MICROSECONDS_PER_SECOND)
            end_frame = floor(Fraction(interval.end_us) * rate / MICROSECONDS_PER_SECOND)
        if end_frame <= start_frame:
            warnings.append(
                f"Interval {interval.start_us}:{interval.end_us} has no complete frame; skipped."
            )
            continue
        start_us_fraction = Fraction(start_frame * MICROSECONDS_PER_SECOND, 1) / rate
        end_us_fraction = Fraction(end_frame * MICROSECONDS_PER_SECOND, 1) / rate
        start_us = ceil(start_us_fraction)
        end_us = floor(end_us_fraction)
        if end_us <= start_us:
            warnings.append(
                "A frame-aligned interval was not representable in microseconds and was skipped."
            )
            continue
        result.append(
            RemoveInterval(
                start_us=start_us,
                end_us=end_us,
                duration_us=end_us - start_us,
                reason=interval.reason,
                frame_start=start_frame,
                frame_end=end_frame,
            )
        )
    return _merge_intervals(result), warnings


def _cut_segments(
    segments: list[TimelineSegment],
    intervals: list[RemoveInterval],
    plan_id: UUID,
) -> list[KeepSegment]:
    keeps: list[KeepSegment] = []
    timeline_cursor = 0
    ordered_cuts = iter(intervals)
    cut = next(ordered_cuts, None)
    for segment in segments:
        segment_start = segment.timeline_start_us
        segment_end = segment_start + segment.timeline_duration_us
        cursor = segment_start
        pieces: list[tuple[int, int]] = []
        while cut is not None and cut.end_us <= segment_start:
            cut = next(ordered_cuts, None)
        while cut is not None and cut.start_us < segment_end:
            if cut.start_us > cursor:
                pieces.append((cursor, min(cut.start_us, segment_end)))
            cursor = max(cursor, min(cut.end_us, segment_end))
            if cut.end_us <= segment_end:
                cut = next(ordered_cuts, None)
            else:
                break
        if cursor < segment_end:
            pieces.append((cursor, segment_end))
        for piece_index, (piece_start, piece_end) in enumerate(pieces):
            if piece_end <= piece_start:
                continue
            source_start = segment.source_start_us + piece_start - segment_start
            duration = piece_end - piece_start
            output_id = (
                segment.segment_id
                if piece_index == 0
                else str(uuid5(plan_id, f"{segment.segment_id}:{piece_start}:{piece_end}")).upper()
            )
            keeps.append(
                KeepSegment(
                    original_segment_id=segment.segment_id,
                    segment_id=output_id,
                    asset_id=segment.asset_id or "",
                    source_start_us=source_start,
                    source_duration_us=duration,
                    timeline_start_us=timeline_cursor,
                    timeline_duration_us=duration,
                )
            )
            timeline_cursor += duration
    return keeps


def create_cut_plan(
    snapshot: ProjectSnapshot,
    intervals: list[RemoveInterval],
    probe: MediaProbeResult,
    identity: MediaIdentity,
    *,
    max_removal_ratio: Decimal = Decimal("0.7"),
    warnings: list[str] | None = None,
    profile: str | None = None,
    effective_configuration: dict[str, str | int | float] | None = None,
    analysis_operation_id: UUID | None = None,
    plan_id: UUID | None = None,
) -> CutPlan:
    """Build a generic frame-safe plan from original timeline coordinates."""
    if (
        not max_removal_ratio.is_finite()
        or not MIN_REMOVAL_RATIO <= max_removal_ratio <= MAX_REMOVAL_RATIO
    ):
        raise InvalidCutPlanError("Maximum removal ratio must be between 0.1 and 0.7.")
    segments, asset_id, duration = _validate_project_timeline(snapshot)
    if identity.canonical_path != probe.media_path.resolve(strict=True):
        raise InvalidCutPlanError("Media identity does not match the probed timeline asset.")
    frame_rate = _validate_frame_rate(snapshot, probe)
    asset = next(item for item in snapshot.media_assets if item.asset_id == asset_id)
    for segment in segments:
        if (
            asset.duration_us is not None
            and segment.source_start_us + segment.source_duration_us
            > asset.duration_us + BOUNDARY_TOLERANCE_US
        ):
            raise InvalidCutPlanError(
                "A timeline segment exceeds the editor-reported media duration."
            )
        if (
            probe.duration_us is not None
            and segment.source_start_us + segment.source_duration_us
            > probe.duration_us + BOUNDARY_TOLERANCE_US
        ):
            raise InvalidCutPlanError("A timeline segment exceeds the probed media duration.")

    for interval in intervals:
        if (
            interval.start_us < 0
            or interval.end_us <= interval.start_us
            or interval.end_us > duration
        ):
            raise InvalidCutIntervalError(
                "Removal interval must be positive and within the original timeline."
            )
    normalized = _merge_intervals(intervals)
    normalized, quantize_warnings = _quantize_inward(normalized, frame_rate)
    normalized = [item for item in normalized if item.start_us >= 0 and item.end_us <= duration]
    removed = sum(item.duration_us for item in normalized)
    if removed >= duration:
        raise EmptyTimelineNotAllowedError("The operation would remove the complete timeline.")
    if Decimal(removed) / Decimal(duration) > max_removal_ratio:
        raise RemovalLimitExceededError("The operation exceeds the configured removal limit.")

    plan_id = plan_id or uuid4()
    keeps = (
        _cut_segments(segments, normalized, plan_id)
        if normalized
        else [
            KeepSegment(
                original_segment_id=segment.segment_id,
                segment_id=segment.segment_id,
                asset_id=segment.asset_id or "",
                source_start_us=segment.source_start_us,
                source_duration_us=segment.source_duration_us,
                timeline_start_us=segment.timeline_start_us,
                timeline_duration_us=segment.timeline_duration_us,
            )
            for segment in segments
        ]
    )
    if not keeps:
        raise EmptyTimelineNotAllowedError("The operation would remove the complete timeline.")
    if sum(item.timeline_duration_us for item in keeps) != duration - removed:
        raise InvalidCutPlanError("Planned keep segments do not match the expected final duration.")
    plan_warnings = list(warnings or []) + quantize_warnings
    state = "READY" if removed else "NO_CHANGES"
    project_id = snapshot.project_reference.project_id
    if not project_id:
        raise ProjectIncompatibleError("The selected project has no stable project ID.")
    return CutPlan(
        plan_id=plan_id,
        status=state,
        project_id=project_id,
        project_name=snapshot.project_reference.project_name
        or snapshot.project_reference.project_path.name,
        project_path=snapshot.project_reference.project_path.resolve(strict=True),
        project_fingerprint=snapshot.project_fingerprint,
        original_duration_us=duration,
        expected_duration_us=duration - removed,
        total_removed_us=removed,
        frame_rate=frame_rate,
        remove_intervals=normalized,
        keep_segments=keeps,
        media_identity=identity,
        max_removal_ratio=max_removal_ratio,
        warnings=plan_warnings,
        profile=profile,
        effective_configuration=effective_configuration,
        analysis_operation_id=analysis_operation_id,
    )


def plan_silence_intervals(
    snapshot: ProjectSnapshot,
    analysis: SilenceAnalysisResult,
    *,
    padding_before_us: int | None = None,
    padding_after_us: int | None = None,
) -> tuple[list[RemoveInterval], list[str]]:
    """Convert mapped silence into generic removal intervals without altering analysis."""
    if (
        analysis.project_id != snapshot.project_reference.project_id
        or analysis.project_fingerprint != snapshot.project_fingerprint
        or analysis.timeline_duration_us != snapshot.timeline.duration_us
    ):
        raise InvalidCutPlanError(
            "Silence analysis does not belong to the current project snapshot."
        )
    config = analysis.effective_configuration
    before = config.padding_before_us if padding_before_us is None else padding_before_us
    after = config.padding_after_us if padding_after_us is None else padding_after_us
    if before < 0 or after < 0 or before > 600_000_000 or after > 600_000_000:
        raise InvalidCutIntervalError("Padding must be between zero and ten minutes.")
    segments = {
        segment.segment_id: segment
        for track in snapshot.timeline.tracks
        for segment in track.segments
    }
    mapped = sorted(
        analysis.timeline_silences, key=lambda item: (item.timeline_start_us, item.timeline_end_us)
    )
    runs: list[tuple[int, int, str, int]] = []
    for item in mapped:
        segment = segments.get(item.segment_id)
        if segment is None or item.asset_id != segment.asset_id:
            raise InvalidCutPlanError(
                "Mapped silence references an unknown project segment or asset."
            )
        if (
            item.source_start_us < segment.source_start_us
            or item.source_end_us > segment.source_start_us + segment.source_duration_us
            or item.timeline_start_us
            != segment.timeline_start_us + item.source_start_us - segment.source_start_us
            or item.duration_us != item.timeline_end_us - item.timeline_start_us
        ):
            raise InvalidCutPlanError(
                "Mapped silence coordinates do not agree with the project timeline."
            )
        if runs and item.timeline_start_us <= runs[-1][1]:
            previous_start, previous_end, previous_segment_id, previous_source_end = runs[-1]
            previous_segment = segments[previous_segment_id]
            continuous = item.segment_id == previous_segment_id or (
                previous_segment.timeline_start_us + previous_segment.timeline_duration_us
                == segment.timeline_start_us
                and previous_source_end == item.source_start_us
            )
            if continuous:
                runs[-1] = (
                    previous_start,
                    max(previous_end, item.timeline_end_us),
                    item.segment_id,
                    item.source_end_us,
                )
                continue
        runs.append(
            (item.timeline_start_us, item.timeline_end_us, item.segment_id, item.source_end_us)
        )

    duration = snapshot.timeline.duration_us or 0
    intervals: list[RemoveInterval] = []
    warnings: list[str] = []
    for start, end, _segment_id, _source_end in runs:
        effective_start = start if start == 0 else start + after
        effective_end = end if end == duration else end - before
        if effective_end <= effective_start:
            warnings.append(f"Padded silence interval {start}:{end} is empty and was discarded.")
            continue
        intervals.append(
            RemoveInterval(
                start_us=effective_start,
                end_us=effective_end,
                duration_us=effective_end - effective_start,
                reason="silence",
            )
        )
    return _merge_intervals(intervals), warnings
