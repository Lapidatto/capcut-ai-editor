"""Offline-only writer for the locally validated CapCut draft schema."""

from __future__ import annotations

import hashlib
import json
import msvcrt
import os
import shutil
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from typing import Any
from uuid import uuid4

from video_editor.audio.ffprobe import has_constant_video_frame_timing, probe_media
from video_editor.core.config import Settings
from video_editor.core.errors import (
    CapCutProjectOpenError,
    CapCutStateUnknownError,
    InvalidCutPlanError,
    MediaStateChangedError,
    ProjectEditInProgressError,
    ProjectIncompatibleError,
    ProjectStateChangedError,
    ProjectValidationError,
    ProjectWriteError,
    RecoveryRequiredError,
)
from video_editor.core.models.audio import MediaProbeResult
from video_editor.core.models.editing import (
    MAX_1X_DURATION_ROUNDING_US,
    CutPlan,
    EditOperationResult,
)
from video_editor.core.models.project import ProjectReference, ProjectSelector, ProjectSnapshot
from video_editor.editing.cut_planner import create_cut_plan, media_identity
from video_editor.integrations.capcut.discovery import CONTENT_FILE, META_FILE
from video_editor.integrations.capcut.normalizer import mirror_signature, normalize_project
from video_editor.integrations.capcut.reader import (
    CapCutProjectReader,
)
from video_editor.integrations.capcut.runtime import (
    VALIDATED_CAPCUT_BUILDS,
    capcut_process_state,
    installed_capcut_build,
)
from video_editor.services.backup import create_project_backup, sha256_file, write_json_atomic

TERMINAL_JOURNAL_STATES = {"COMMITTED", "ROLLED_BACK"}
KNOWN_KEYFRAME_GROUPS = {
    "videos",
    "audios",
    "texts",
    "stickers",
    "filters",
    "adjusts",
    "handwrites",
    "effects",
}
EMPTY_CAPCUT_MATERIAL_GROUPS = {
    "audios",
    "images",
    "texts",
    "effects",
    "video_effects",
    "audio_effects",
    "plugin_effects",
    "transitions",
    "material_animations",
    "audio_fades",
    "beats",
    "audio_pannings",
    "audio_pitch_shifts",
    "realtime_denoises",
    "vocal_beautifys",
    "digital_humans",
    "digital_human_model_dressing",
    "captions",
}


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProjectWriteError(f"Could not read CapCut project file {path.name}.") from exc
    if not isinstance(value, dict):
        raise ProjectWriteError(f"CapCut project file {path.name} is not a JSON object.")
    return value


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _store(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


@contextmanager
def _project_lock(workspace: Path, project_id: str) -> Iterator[None]:
    """Acquire a process-owned Windows byte-range lock; the OS releases it on exit."""
    lock_dir = workspace / "locks" / "capcut"
    lock_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(project_id.encode("utf-8")).hexdigest()
    lock_path = lock_dir / f"{key}.lock"
    with lock_path.open("a+b") as stream:
        stream.seek(0, os.SEEK_END)
        if stream.tell() == 0:
            stream.write(b"\0")
            stream.flush()
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ProjectEditInProgressError(
                "Another edit or recovery operation is using this project."
            ) from exc
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def _process_is_closed() -> None:
    state, names = capcut_process_state()
    if state == "OPEN":
        raise CapCutProjectOpenError("CapCut is running; direct project-file writes are blocked.")
    if state == "UNKNOWN":
        raise CapCutStateUnknownError(
            "The CapCut process state could not be established; project writes are blocked."
        )


def _assert_workspace_separate(workspace: Path, project_path: Path, media_path: Path) -> None:
    workspace_root = workspace.resolve(strict=False)
    project_root = project_path.resolve(strict=True)
    media_file = media_path.resolve(strict=True)
    for candidate in (
        workspace_root / "transactions" / "capcut",
        workspace_root / "backups" / "capcut",
    ):
        resolved = candidate.resolve(strict=False)
        if resolved.is_relative_to(project_root):
            raise ProjectWriteError("Backup or transaction storage overlaps the project folder.")
        if resolved == media_file:
            raise ProjectWriteError("Backup or transaction storage overlaps source media.")


def _assert_workspace_writable(workspace: Path) -> None:
    candidate = workspace
    while not candidate.exists() and candidate != candidate.parent:
        candidate = candidate.parent
    if not candidate.is_dir() or not os.access(candidate, os.W_OK):
        raise ProjectWriteError("The configured workspace is not writable.")


def _assert_validated_build(settings: Settings) -> str:
    if settings.integrations.capcut.execution_mode == "live":
        raise ProjectIncompatibleError("Live editing is not implemented; use offline mode.")
    build = installed_capcut_build()
    if build is None or build not in VALIDATED_CAPCUT_BUILDS:
        raise ProjectIncompatibleError(
            "The installed CapCut build does not match a build validated for offline writing."
        )
    return build


def _validate_keyframes(draft: dict[str, Any]) -> None:
    keyframes = draft.get("keyframes")
    if not isinstance(keyframes, dict) or set(keyframes) != KNOWN_KEYFRAME_GROUPS:
        raise ProjectIncompatibleError("Keyframe groups are unknown; offline writing is blocked.")
    if any(not isinstance(rows, list) or rows for rows in keyframes.values()):
        raise ProjectIncompatibleError(
            "Active or unknown keyframes are not supported by the writer."
        )
    if draft.get("keyframe_graph_list") not in (None, []):
        raise ProjectIncompatibleError("Active keyframe graph data is not supported by the writer.")
    for track in draft.get("tracks", []):
        for segment in track.get("segments", []):
            for field in ("keyframe_refs", "common_keyframes", "lyric_keyframes"):
                if segment.get(field) not in (None, []):
                    raise ProjectIncompatibleError(
                        "Segment keyframe references are not supported by the writer."
                    )


def _validate_project_features(snapshot: ProjectSnapshot, draft: dict[str, Any]) -> None:
    if snapshot.editor != "CapCut Desktop" or snapshot.compatibility.schema_status != "SUPPORTED":
        raise ProjectIncompatibleError("Only the supported CapCut draft schema can be written.")
    if len(draft.get("tracks", [])) != 1 or draft["tracks"][0].get("type") != "video":
        raise ProjectIncompatibleError("Writer requires exactly one primary video track.")
    features = {feature.feature: feature.status for feature in snapshot.detected_features}
    for name in (
        "multiple_video_tracks",
        "audio_tracks",
        "external_audio_references",
        "captions_or_text",
        "effects",
        "transitions",
        "unknown_track_types",
        "unknown_material_groups",
    ):
        if features.get(name) != "NOT_DETECTED":
            raise ProjectIncompatibleError(f"Project feature {name!r} blocks offline writing.")
    if features.get("embedded_audio") != "DETECTED":
        raise ProjectIncompatibleError("The video source must report embedded audio.")
    materials = draft.get("materials")
    if not isinstance(materials, dict):
        raise ProjectIncompatibleError("CapCut media materials are malformed.")
    for group in EMPTY_CAPCUT_MATERIAL_GROUPS:
        value = materials.get(group, [])
        if not isinstance(value, list) or value:
            raise ProjectIncompatibleError(f"CapCut material group {group!r} is active or unknown.")
    speeds = materials.get("speeds", [])
    if not isinstance(speeds, list) or any(
        not isinstance(item, dict)
        or item.get("type") != "speed"
        or item.get("mode") != 0
        or item.get("speed") != 1.0
        or item.get("curve_speed") is not None
        for item in speeds
    ):
        raise ProjectIncompatibleError("Only default 1x CapCut speed materials are supported.")
    vocal_separations = materials.get("vocal_separations", [])
    if not isinstance(vocal_separations, list) or any(
        not isinstance(item, dict)
        or item.get("type") != "vocal_separation"
        or item.get("choice") != 0
        or item.get("removed_sounds") != []
        or item.get("time_range") is not None
        or item.get("production_path") != ""
        or item.get("final_algorithm") != ""
        or item.get("enter_from") != ""
        for item in vocal_separations
    ):
        raise ProjectIncompatibleError("Active or unknown vocal separation is not supported.")
    _validate_keyframes(draft)
    segments = draft["tracks"][0].get("segments")
    if not isinstance(segments, list) or not segments:
        raise ProjectIncompatibleError("Writer requires one or more video segments.")
    ids: set[str] = set()
    for segment in segments:
        if not isinstance(segment, dict):
            raise ProjectIncompatibleError("CapCut segment structure is malformed.")
        segment_id = segment.get("id")
        if not isinstance(segment_id, str) or not segment_id.strip() or segment_id in ids:
            raise ProjectIncompatibleError("Segment IDs must be present and unique.")
        ids.add(segment_id)
        if segment.get("speed") != 1 and segment.get("speed") != 1.0:
            raise ProjectIncompatibleError("Only known 1x segment playback is supported.")
        if segment.get("reverse") not in (None, False):
            raise ProjectIncompatibleError("Reverse playback is not supported by the writer.")
        for field in ("source_timerange", "target_timerange"):
            timing = segment.get(field)
            if (
                not isinstance(timing, dict)
                or not isinstance(timing.get("start"), int)
                or not isinstance(timing.get("duration"), int)
            ):
                raise ProjectIncompatibleError("Segment timing fields are unsupported.")
        if (
            abs(
                segment["source_timerange"]["duration"]
                - segment["target_timerange"]["duration"]
            )
            > MAX_1X_DURATION_ROUNDING_US
        ):
            raise ProjectIncompatibleError(
                "Segment source and target durations differ by more than 1 us at 1x."
            )


def _project_files(
    reader: CapCutProjectReader, reference: ProjectReference
) -> tuple[dict[str, Path], str]:
    files = reader._relevant_files(reference.project_path)
    nested_key = next((key for key in files if key.startswith("Timelines/")), None)
    if nested_key is None or set(files) != {META_FILE, CONTENT_FILE, nested_key}:
        raise ProjectIncompatibleError("The project file layout differs from the validated schema.")
    return files, nested_key


def _patch_timeline(draft: dict[str, Any], plan: CutPlan) -> dict[str, Any]:
    content = deepcopy(draft)
    tracks = content.get("tracks")
    if not isinstance(tracks, list) or len(tracks) != 1:
        raise ProjectIncompatibleError("Expected one editable CapCut video track.")
    source_segments = tracks[0].get("segments")
    if not isinstance(source_segments, list):
        raise ProjectIncompatibleError("CapCut video track has an invalid segment list.")
    by_id = {item.get("id"): item for item in source_segments if isinstance(item, dict)}
    if len(by_id) != len(source_segments):
        raise ProjectIncompatibleError("CapCut segment IDs are not unique.")
    output: list[dict[str, Any]] = []
    for keep in plan.keep_segments:
        original = by_id.get(keep.original_segment_id)
        if original is None or original.get("material_id") != keep.asset_id:
            raise ProjectStateChangedError("A planned segment or media reference no longer exists.")
        segment = deepcopy(original)
        segment["id"] = keep.segment_id
        source_range = deepcopy(segment.get("source_timerange"))
        target_range = deepcopy(segment.get("target_timerange"))
        if not isinstance(source_range, dict) or not isinstance(target_range, dict):
            raise ProjectIncompatibleError("A segment time range has an unknown structure.")
        source_range["start"] = keep.source_start_us
        source_range["duration"] = keep.source_duration_us
        target_range["start"] = keep.timeline_start_us
        target_range["duration"] = keep.timeline_duration_us
        segment["source_timerange"] = source_range
        segment["target_timerange"] = target_range
        output.append(segment)
    tracks[0]["segments"] = output
    content["duration"] = plan.expected_duration_us
    return content


def _validate_staged(
    root: dict[str, Any],
    nested: dict[str, Any],
    metadata: dict[str, Any],
    plan: CutPlan,
    project_path: Path,
) -> None:
    if mirror_signature(root) != mirror_signature(nested):
        raise ProjectValidationError("Staged CapCut timeline mirrors do not match.")
    if (
        root.get("duration") != plan.expected_duration_us
        or nested.get("duration") != plan.expected_duration_us
    ):
        raise ProjectValidationError("Staged CapCut timeline duration is incorrect.")
    if (
        metadata.get("draft_id") != plan.project_id
        or metadata.get("tm_duration") != plan.expected_duration_us
    ):
        raise ProjectValidationError("Staged project identity or duration metadata is incorrect.")
    normalized = normalize_project(root, project_path)
    if normalized.timeline.duration_us != plan.expected_duration_us:
        raise ProjectValidationError(
            "Staged project cannot be normalized to the expected duration."
        )
    actual = [segment for track in normalized.timeline.tracks for segment in track.segments]
    if len(actual) != len(plan.keep_segments):
        raise ProjectValidationError("Staged project segment count differs from the CutPlan.")
    for actual_segment, expected in zip(actual, plan.keep_segments, strict=True):
        if (
            actual_segment.segment_id != expected.segment_id
            or actual_segment.asset_id != expected.asset_id
            or actual_segment.source_start_us != expected.source_start_us
            or actual_segment.source_duration_us != expected.source_duration_us
            or actual_segment.timeline_start_us != expected.timeline_start_us
            or actual_segment.timeline_duration_us != expected.timeline_duration_us
        ):
            raise ProjectValidationError("Staged segment ranges differ from the CutPlan.")


class CapCutProjectWriter:
    """Persist a validated CutPlan only when CapCut is closed and the build matches."""

    def __init__(self, reader: CapCutProjectReader, settings: Settings) -> None:
        self.reader = reader
        self.settings = settings
        self.workspace = settings.workspace.directory.expanduser().resolve(strict=False)

    def _find_pending(self, project_id: str, project_path: Path) -> Path | None:
        root = self.workspace / "transactions" / "capcut" / project_id
        if not root.is_dir():
            return None
        for journal_path in root.glob("*/transaction.json"):
            journal = _read_json(journal_path)
            if journal.get("status") in TERMINAL_JOURNAL_STATES:
                continue
            if Path(str(journal.get("project_path", ""))).resolve(
                strict=False
            ) != project_path.resolve(strict=True):
                continue
            return journal_path
        return None

    def preflight(
        self, selector: ProjectSelector, *, dry_run: bool = False
    ) -> ProjectSnapshot:
        """Check write eligibility before expensive media work; never write on dry-run."""
        _assert_validated_build(self.settings)
        _process_is_closed()
        reference = self.reader.resolve_project(selector)
        if not reference.project_id:
            raise ProjectIncompatibleError("The selected project has no stable project ID.")
        _assert_workspace_writable(self.workspace)
        with _project_lock(self.workspace, reference.project_id):
            pending = self._find_pending(reference.project_id, reference.project_path)
            if pending is not None:
                error = RecoveryRequiredError(
                    "An interrupted operation needs recovery before another edit."
                )
                if dry_run:
                    error.operation_state = {
                        "project_changed": None,
                        "recovered": False,
                        "recovery_available": True,
                        "state_known": False,
                    }
                    raise error
                try:
                    self._rollback(_read_json(pending), pending)
                except Exception as recovery_exc:
                    recovery_exc.operation_state = {
                        "project_changed": None,
                        "recovered": False,
                        "recovery_available": True,
                        "state_known": False,
                    }
                    raise
                error.operation_state = {
                    "project_changed": False,
                    "recovered": True,
                    "recovery_available": True,
                    "state_known": True,
                }
                raise error

            snapshot = self.reader.inspect_project(reference)
            files, nested_key = _project_files(self.reader, reference)
            hashes = {key: sha256_file(path) for key, path in files.items()}
            root = self.reader._read_json(files[CONTENT_FILE])
            nested = self.reader._read_json(files[nested_key])
            if {key: sha256_file(path) for key, path in files.items()} != hashes:
                raise ProjectStateChangedError("Project files changed during preflight inspection.")
            if mirror_signature(root) != mirror_signature(nested):
                raise ProjectIncompatibleError("CapCut timeline mirrors disagree before editing.")
            _validate_project_features(snapshot, root)
            assets = [asset for asset in snapshot.media_assets if asset.media_type == "video"]
            if len(assets) != 1 or assets[0].file_path is None or assets[0].exists is not True:
                raise ProjectIncompatibleError("Writer requires one existing local video asset.")
            identity = media_identity(assets[0].file_path)
            _assert_workspace_separate(self.workspace, reference.project_path, identity.canonical_path)
            if self.reader.compute_project_fingerprint(reference) != snapshot.project_fingerprint:
                raise ProjectStateChangedError("Project changed during preflight inspection.")
            return snapshot

    def _rollback(self, journal: dict[str, Any], journal_path: Path) -> None:
        _process_is_closed()
        project_path = Path(str(journal["project_path"])).resolve(strict=True)
        workspace_root = self.workspace.resolve(strict=True)
        entries = journal.get("files")
        if not isinstance(entries, list):
            raise RecoveryRequiredError("Transaction record is incomplete; recovery is required.")
        for entry in entries:
            relative = Path(str(entry["relative_path"]))
            backup_relative = Path(str(entry["backup_path"]))
            if (
                relative.is_absolute()
                or ".." in relative.parts
                or backup_relative.is_absolute()
                or ".." in backup_relative.parts
            ):
                raise RecoveryRequiredError("Transaction record contains an unsafe file path.")
            destination = project_path / relative
            backup = workspace_root / backup_relative
            if not backup.resolve(strict=True).is_relative_to(workspace_root):
                raise RecoveryRequiredError("Transaction backup escaped the application workspace.")
            old_hash, new_hash = str(entry["original_sha256"]), str(entry["new_sha256"])
            backup_hash = sha256_file(backup)
            current_hash = sha256_file(destination) if destination.exists() else "MISSING"
            if backup_hash != old_hash or current_hash not in {old_hash, new_hash, "MISSING"}:
                raise RecoveryRequiredError(
                    "Project files changed unexpectedly; automatic recovery stopped."
                )
        journal["status"] = "ROLLING_BACK"
        write_json_atomic(journal_path, journal)
        for entry in journal["files"]:
            _process_is_closed()
            relative = Path(entry["relative_path"])
            destination = project_path / relative
            backup = workspace_root / Path(entry["backup_path"])
            current_hash = sha256_file(destination) if destination.exists() else "MISSING"
            if current_hash == entry["original_sha256"]:
                continue
            temporary = self.workspace / "transactions" / "recovery" / f"{uuid.uuid4().hex}.tmp"
            temporary.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(backup, temporary)
            if sha256_file(temporary) != entry["original_sha256"]:
                raise RecoveryRequiredError("Backup verification failed during recovery.")
            os.replace(temporary, destination)
            if sha256_file(destination) != entry["original_sha256"]:
                raise RecoveryRequiredError("Recovered project file failed its hash check.")
        reference = self.reader.resolve_project(ProjectSelector(project_path=project_path))
        recovered_snapshot = self.reader.inspect_project(reference)
        if recovered_snapshot.project_fingerprint != journal.get("original_project_fingerprint"):
            raise RecoveryRequiredError(
                "Recovered project fingerprint does not match its baseline."
            )
        journal["status"] = "ROLLED_BACK"
        journal["recovered"] = True
        write_json_atomic(journal_path, journal)

    def _prepare(
        self, plan: CutPlan, media_probe: MediaProbeResult | None = None
    ) -> tuple[
        str,
        ProjectReference,
        ProjectSnapshot,
        dict[str, Path],
        dict[str, dict[str, Any]],
        dict[str, str],
    ]:
        build = _assert_validated_build(self.settings)
        _process_is_closed()
        reference = self.reader.resolve_project(
            ProjectSelector(
                project_path=plan.project_path if plan.project_path is not None else None,
                project_id=plan.project_id if plan.project_path is None else None,
            )
        )
        if reference.project_name != plan.project_name:
            raise ProjectStateChangedError("Project identity no longer matches this plan.")
        snapshot = self.reader.inspect_project(reference)
        if snapshot.project_fingerprint != plan.project_fingerprint:
            raise ProjectStateChangedError("The project changed after this CutPlan was created.")
        files, nested_key = _project_files(self.reader, reference)
        source_hashes = {key: sha256_file(path) for key, path in files.items()}
        root = self.reader._read_json(files[CONTENT_FILE])
        nested = self.reader._read_json(files[nested_key])
        metadata = self.reader._read_json(files[META_FILE])
        if {key: sha256_file(path) for key, path in files.items()} != source_hashes:
            raise ProjectStateChangedError("Project files changed while they were being read.")
        if mirror_signature(root) != mirror_signature(nested):
            raise ProjectIncompatibleError("CapCut timeline mirrors disagree before writing.")
        _validate_project_features(snapshot, root)
        assets = [asset for asset in snapshot.media_assets if asset.media_type == "video"]
        if len(assets) != 1 or assets[0].file_path is None or not assets[0].exists:
            raise ProjectIncompatibleError("Writer requires one existing local video asset.")
        current_identity = media_identity(assets[0].file_path)
        _assert_workspace_separate(
            self.workspace, reference.project_path, current_identity.canonical_path
        )
        if current_identity != plan.media_identity:
            raise MediaStateChangedError("The source media identity changed after planning.")
        probe = media_probe
        if probe is not None:
            if probe.media_path.resolve(strict=True) != current_identity.canonical_path:
                raise InvalidCutPlanError("Cached media inspection does not match this project.")
            if not probe.video_streams or probe.video_streams[0].constant_frame_timing is not True:
                raise InvalidCutPlanError("Cached media inspection lacks verified frame timing.")
        else:
            probe = probe_media(
                assets[0].file_path,
                executable=self.settings.tools.ffprobe.executable,
            )
            if probe.video_streams:
                stream = probe.video_streams[0]
                probe.video_streams[0].constant_frame_timing = has_constant_video_frame_timing(
                    assets[0].file_path,
                    expected_frame_rate=stream.average_frame_rate,
                    timebase=stream.timebase,
                    executable=self.settings.tools.ffprobe.executable,
                )
        rebuilt = create_cut_plan(
            snapshot,
            list(plan.remove_intervals),
            probe,
            current_identity,
            max_removal_ratio=plan.max_removal_ratio,
            warnings=list(plan.warnings),
            profile=plan.profile,
            effective_configuration=plan.effective_configuration,
            analysis_operation_id=plan.analysis_operation_id,
            plan_id=plan.plan_id,
        )
        if rebuilt.model_dump(mode="json", exclude={"warnings"}) != plan.model_dump(
            mode="json", exclude={"warnings"}
        ):
            raise InvalidCutPlanError(
                "CutPlan does not match the deterministic current transformation."
            )
        root_after = self.reader.compute_project_fingerprint(reference)
        if root_after != plan.project_fingerprint:
            raise ProjectStateChangedError("Project files changed while the CutPlan was validated.")
        outputs = {
            CONTENT_FILE: _patch_timeline(root, plan),
            nested_key: _patch_timeline(nested, plan),
        }
        metadata_out = deepcopy(metadata)
        metadata_out["tm_duration"] = plan.expected_duration_us
        outputs[META_FILE] = metadata_out
        root_out = outputs[CONTENT_FILE]
        nested_out = outputs[nested_key]
        _validate_staged(root_out, nested_out, metadata_out, plan, reference.project_path)
        return build, reference, snapshot, files, outputs, source_hashes

    def apply(
        self,
        plan: CutPlan,
        *,
        dry_run: bool = False,
        media_probe: MediaProbeResult | None = None,
    ) -> EditOperationResult:
        if plan.status == "NO_CHANGES":
            return EditOperationResult(
                status="NO_CHANGES",
                operation="apply_cuts",
                operation_id=uuid4(),
                project_id=plan.project_id,
                original_duration_us=plan.original_duration_us,
                final_duration_us=plan.original_duration_us,
                planned_cuts=0,
                planned_removed_duration_us=0,
                removed_duration_us=0,
                cuts_applied=0,
                segments_before=len(plan.keep_segments),
                segments_after=len(plan.keep_segments),
                structural_validation="NOT_PERFORMED",
                project_changed=False,
                warnings=plan.warnings,
            )
        with _project_lock(self.workspace, plan.project_id):
            return self._apply_locked(plan, dry_run=dry_run, media_probe=media_probe)

    def _apply_locked(
        self, plan: CutPlan, *, dry_run: bool, media_probe: MediaProbeResult | None = None
    ) -> EditOperationResult:
        _process_is_closed()
        reference = self.reader.resolve_project(
            ProjectSelector(
                project_path=plan.project_path if plan.project_path is not None else None,
                project_id=plan.project_id if plan.project_path is None else None,
            )
        )
        pending = self._find_pending(plan.project_id, reference.project_path)
        if pending is not None:
            if dry_run:
                error = RecoveryRequiredError(
                    "Interrupted operation detected; dry-run made no changes. "
                    "Apply to recover first."
                )
                error.operation_state = {
                    "project_changed": None,
                    "recovered": False,
                    "recovery_available": True,
                    "state_known": False,
                }
                raise error
            try:
                self._rollback(_read_json(pending), pending)
            except Exception as recovery_exc:
                recovery_exc.operation_state = {
                    "project_changed": None,
                    "recovered": False,
                    "recovery_available": True,
                    "state_known": False,
                }
                raise
            error = RecoveryRequiredError(
                "Interrupted operation was recovered; create a fresh plan before editing."
            )
            error.operation_state = {
                "project_changed": False,
                "recovered": True,
                "recovery_available": True,
                "state_known": True,
            }
            raise error
        build, reference, snapshot, files, outputs, original_hashes = self._prepare(
            plan, media_probe
        )
        if dry_run:
            return EditOperationResult(
                status="DRY_RUN",
                operation="apply_cuts",
                operation_id=uuid4(),
                project_id=plan.project_id,
                original_duration_us=plan.original_duration_us,
                final_duration_us=plan.expected_duration_us,
                final_duration_is_estimate=True,
                planned_cuts=len(plan.remove_intervals),
                planned_removed_duration_us=plan.total_removed_us,
                removed_duration_us=0,
                cuts_applied=0,
                segments_before=snapshot.timeline.segment_count,
                segments_after=len(plan.keep_segments),
                structural_validation="PASSED",
                project_changed=False,
                warnings=[*plan.warnings, f"Validated for CapCut {build}; no files changed."],
            )

        operation_id = uuid4()
        transaction = (
            self.workspace / "transactions" / "capcut" / plan.project_id / str(operation_id)
        )
        staged_root = transaction / "staged"
        journal_path = transaction / "transaction.json"
        staged_paths: dict[str, Path] = {}
        for relative, value in outputs.items():
            destination = staged_root / relative
            _store(destination, _json_bytes(value))
            staged_paths[relative] = destination
        try:
            if os.stat(staged_root).st_dev != os.stat(reference.project_path).st_dev:
                raise ProjectWriteError(
                    "Workspace staging and project must share a volume for atomic replacement."
                )
        except OSError as exc:
            raise ProjectWriteError("Project staging volume could not be verified.") from exc

        backup_root, backup_entries = create_project_backup(
            project_path=reference.project_path,
            project_files=files,
            workspace=self.workspace,
            project_id=plan.project_id,
            operation_id=operation_id,
        )
        if not backup_root.resolve(strict=True).is_relative_to(self.workspace.resolve(strict=True)):
            raise ProjectWriteError("The verified backup path escaped the configured workspace.")
        backup_manifest = {
            "operation_id": str(operation_id),
            "project_id": plan.project_id,
            "original_project_fingerprint": plan.project_fingerprint,
            "files": backup_entries,
        }
        write_json_atomic(backup_root / "manifest.json", backup_manifest)
        for relative, entry in backup_entries.items():
            if entry["original_sha256"] != original_hashes[relative]:
                raise ProjectStateChangedError(
                    "The project changed while its backup was being prepared."
                )

        entries = []
        workspace_root = self.workspace.resolve(strict=True)
        for relative, staged in staged_paths.items():
            entries.append(
                {
                    "relative_path": relative,
                    "backup_path": backup_entries[relative]["backup_path"],
                    "original_sha256": original_hashes[relative],
                    "new_sha256": sha256_file(staged),
                    "replaced": False,
                }
            )
        journal: dict[str, Any] = {
            "schema_version": 1,
            "operation_id": str(operation_id),
            "project_id": plan.project_id,
            "project_path": str(reference.project_path.resolve(strict=True)),
            "original_project_fingerprint": plan.project_fingerprint,
            "backup_root": backup_root.relative_to(workspace_root).as_posix(),
            "status": "PREPARED",
            "files": entries,
        }
        write_json_atomic(journal_path, journal)
        try:
            if self.reader.compute_project_fingerprint(reference) != plan.project_fingerprint:
                raise ProjectStateChangedError("Project changed immediately before writing.")
            if {key: sha256_file(path) for key, path in files.items()} != original_hashes:
                raise ProjectStateChangedError(
                    "Exact project files changed immediately before writing."
                )
            _assert_validated_build(self.settings)
            _process_is_closed()
            journal["status"] = "WRITING"
            write_json_atomic(journal_path, journal)
            for entry in journal["files"]:
                _assert_validated_build(self.settings)
                _process_is_closed()
                target = reference.project_path / entry["relative_path"]
                if sha256_file(target) != entry["original_sha256"]:
                    raise ProjectStateChangedError(
                        "A project file changed during the write operation."
                    )
                os.replace(staged_paths[entry["relative_path"]], target)
                entry["replaced"] = True
                write_json_atomic(journal_path, journal)
            _process_is_closed()
            written = self.reader.inspect_project(reference)
            _validate_written_snapshot(written, plan)
            if media_identity(plan.media_identity.canonical_path) != plan.media_identity:
                raise MediaStateChangedError("Source media changed during the project write.")
            journal["status"] = "COMMITTED"
            journal["new_project_fingerprint"] = written.project_fingerprint
            write_json_atomic(journal_path, journal)
            return EditOperationResult(
                status="SUCCESS",
                operation="apply_cuts",
                operation_id=operation_id,
                project_id=plan.project_id,
                original_duration_us=plan.original_duration_us,
                final_duration_us=written.timeline.duration_us or 0,
                removed_duration_us=plan.total_removed_us,
                cuts_applied=len(plan.remove_intervals),
                segments_before=snapshot.timeline.segment_count,
                segments_after=written.timeline.segment_count,
                backup_id=str(operation_id),
                planned_cuts=len(plan.remove_intervals),
                planned_removed_duration_us=plan.total_removed_us,
                structural_validation="PASSED",
                project_changed=True,
                recovery_available=True,
                warnings=[*plan.warnings, f"Offline write validated for CapCut {build}."],
            )
        except Exception as exc:
            journal["failure_type"] = type(exc).__name__
            journal["failure_message"] = str(exc)
            try:
                _process_is_closed()
                self._rollback(journal, journal_path)
            except Exception as recovery_exc:
                journal["status"] = "RECOVERY_REQUIRED"
                journal["recovery_error"] = type(recovery_exc).__name__
                try:
                    write_json_atomic(journal_path, journal)
                except Exception:
                    pass
                error = RecoveryRequiredError(
                    "Write failed; recovery is unverified and the backup was preserved."
                )
                error.operation_state = {
                    "project_changed": None,
                    "recovered": False,
                    "recovery_available": True,
                    "state_known": False,
                    "writer_operation_id": str(operation_id),
                }
                raise error from recovery_exc
            error = ProjectWriteError(
                "Project write failed; the original project state was restored and verified."
            )
            error.operation_state = {
                "project_changed": False,
                "recovered": True,
                "recovery_available": True,
                "state_known": True,
                "writer_operation_id": str(operation_id),
            }
            raise error from exc


def _validate_written_snapshot(snapshot: ProjectSnapshot, plan: CutPlan) -> None:
    if snapshot.project_reference.project_id != plan.project_id:
        raise ProjectValidationError("Written project identity changed unexpectedly.")
    if snapshot.timeline.duration_us != plan.expected_duration_us:
        raise ProjectValidationError("Written timeline duration differs from the CutPlan.")
    segments = [segment for track in snapshot.timeline.tracks for segment in track.segments]
    if len(segments) != len(plan.keep_segments):
        raise ProjectValidationError("Written timeline segment count differs from the CutPlan.")
    if snapshot.compatibility.schema_status != "SUPPORTED":
        raise ProjectValidationError(
            "Written CapCut project is not readable by the supported schema."
        )
    for actual, expected in zip(segments, plan.keep_segments, strict=True):
        if (
            actual.segment_id != expected.segment_id
            or actual.asset_id != expected.asset_id
            or actual.source_start_us != expected.source_start_us
            or actual.source_duration_us != expected.source_duration_us
            or actual.timeline_start_us != expected.timeline_start_us
            or actual.timeline_duration_us != expected.timeline_duration_us
            or actual.playback_speed != 1
        ):
            raise ProjectValidationError("Written segment ranges differ from the CutPlan.")
    if any(
        segment.timeline_start_us != end
        for segment, end in zip(
            segments,
            [0] + [item.timeline_start_us + item.timeline_duration_us for item in segments[:-1]],
            strict=True,
        )
    ):
        raise ProjectValidationError("Written timeline contains an unexpected gap or overlap.")
    if not segments or (
        segments[-1].timeline_start_us + segments[-1].timeline_duration_us
        != plan.expected_duration_us
    ):
        raise ProjectValidationError("Written timeline end differs from its expected duration.")
