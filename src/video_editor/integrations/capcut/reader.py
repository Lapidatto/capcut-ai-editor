"""Read-only CapCut project discovery, selection, parsing, and snapshots."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from video_editor.core.config import Settings
from video_editor.core.contracts import ProjectReader
from video_editor.core.errors import (
    ConcurrentProjectChangeError,
    ProjectAccessError,
    ProjectIntegrityError,
    UnsupportedSchemaError,
)
from video_editor.core.models.capabilities import CapabilityReport
from video_editor.core.models.project import ProjectReference, ProjectSelector, ProjectSnapshot
from video_editor.integrations.capcut.compatibility import capability_report
from video_editor.integrations.capcut.discovery import (
    CONTENT_FILE,
    META_FILE,
    discover_projects,
    effective_projects_directory,
    resolve_project,
)
from video_editor.integrations.capcut.fingerprint import fingerprint_files
from video_editor.integrations.capcut.inspector import build_snapshot
from video_editor.integrations.capcut.normalizer import mirror_signature, normalize_project
from video_editor.integrations.capcut.schema import detect_schema

MAX_PROJECT_JSON_BYTES = 64 * 1024 * 1024
MAX_STABLE_READ_ATTEMPTS = 2


class CapCutProjectReader(ProjectReader):
    """Read the single locally observed CapCut Desktop draft schema."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.projects_directory = effective_projects_directory(
            settings.integrations.capcut.projects_directory
        )

    def discover_projects(self) -> list[ProjectReference]:
        return discover_projects(self.projects_directory)

    def resolve_project(self, selector: ProjectSelector) -> ProjectReference:
        return resolve_project(self.projects_directory, selector)

    def inspect_project(self, reference: ProjectReference) -> ProjectSnapshot:
        return self.read_project(reference)

    def get_capabilities(self, reference: ProjectReference | None = None) -> CapabilityReport:
        return capability_report(reference)

    def read_project(self, reference: ProjectReference) -> ProjectSnapshot:
        """Read one authorized draft and reject changes during the read operation."""
        authorized = self.resolve_project(ProjectSelector(project_path=reference.project_path))
        project_path = authorized.project_path
        files = self._relevant_files(project_path)
        fingerprint_before = self._fingerprint(files)

        metadata = self._read_json(files[META_FILE])
        root_draft = self._read_json(files[CONTENT_FILE])
        nested_key = next(key for key in files if key.startswith("Timelines/"))
        nested_draft = self._read_json(files[nested_key])

        detection = detect_schema(metadata, root_draft, nested_draft)
        if not detection.supported or detection.schema_id is None:
            detail = " ".join(detection.reasons)
            raise UnsupportedSchemaError(
                f"CapCut project schema is not supported for normalization. {detail}"
            )

        root_id = root_draft["id"].strip()
        timeline_folder = Path(nested_key).parts[1]
        nested_id = nested_draft["id"].strip()
        if (
            timeline_folder.casefold() != root_id.casefold()
            or nested_id.casefold() != root_id.casefold()
        ):
            raise ProjectIntegrityError(
                "Root draft ID, nested draft ID, and nested timeline folder must agree."
            )
        if mirror_signature(root_draft) != mirror_signature(nested_draft):
            raise ProjectIntegrityError(
                "Root and nested CapCut timeline mirrors disagree on IDs, durations, tracks, "
                "segments, intervals, speed, or material references."
            )
        if not self._material_signature(root_draft) == self._material_signature(nested_draft):
            raise ProjectIntegrityError(
                "Root and nested CapCut timeline mirrors disagree on referenced media materials."
            )
        if metadata.get("draft_id") != authorized.project_id:
            raise ProjectIntegrityError("Project ID changed between discovery and project reading.")

        fingerprint_after = self._fingerprint(self._relevant_files(project_path))
        if fingerprint_before != fingerprint_after:
            raise ConcurrentProjectChangeError(
                "CapCut project files changed during inspection. Close the editor and retry."
            )

        normalized = normalize_project(root_draft, project_path)
        if normalized.timeline.duration_us != nested_draft.get("duration"):
            raise ProjectIntegrityError(
                "Normalized duration differs from the nested timeline mirror."
            )
        return build_snapshot(
            authorized,
            normalized,
            fingerprint_after,
            self.settings.integrations.capcut.version,
        )

    def compute_project_fingerprint(self, reference: ProjectReference) -> str:
        """Return a stable fingerprint without hashing referenced source media."""
        authorized = self.resolve_project(ProjectSelector(project_path=reference.project_path))
        return self._fingerprint(self._relevant_files(authorized.project_path))

    def _relevant_files(self, project_path: Path) -> dict[str, Path]:
        if project_path.is_symlink():
            raise ProjectAccessError("Symbolic-link CapCut project directories are not supported.")
        root = project_path.resolve(strict=True)
        metadata_path = root / META_FILE
        root_draft_path = root / CONTENT_FILE
        for path in (metadata_path, root_draft_path):
            if path.is_symlink():
                raise ProjectAccessError(
                    f"Symbolic-link project file is not supported: {path.name}"
                )
            if not path.is_file():
                raise ProjectAccessError(f"Required CapCut project file is missing: {path.name}")

        timelines = root / "Timelines"
        if timelines.is_symlink() or not timelines.is_dir():
            raise ProjectAccessError("CapCut project is missing its supported Timelines directory.")
        nested_files: list[Path] = []
        try:
            children = sorted(
                timelines.iterdir(), key=lambda path: (path.name.casefold(), path.name)
            )
        except OSError as exc:
            raise ProjectAccessError("Cannot list CapCut timeline directory.") from exc
        for child in children:
            if child.is_symlink() or not child.is_dir():
                continue
            nested = child / CONTENT_FILE
            if nested.is_symlink():
                raise ProjectAccessError("Symbolic-link nested timeline files are not supported.")
            if nested.is_file():
                nested_files.append(nested)
        if len(nested_files) != 1:
            raise ProjectAccessError(
                "Expected exactly one nested Timelines/<id>/draft_content.json file."
            )
        nested = nested_files[0]
        relative_nested = nested.relative_to(root).as_posix()
        files = {
            META_FILE: metadata_path,
            CONTENT_FILE: root_draft_path,
            relative_nested: nested,
        }
        for path in files.values():
            try:
                if path.stat().st_size > MAX_PROJECT_JSON_BYTES:
                    raise ProjectAccessError(
                        "CapCut project JSON exceeds the "
                        f"{MAX_PROJECT_JSON_BYTES}-byte safety limit."
                    )
            except OSError as exc:
                raise ProjectAccessError(f"Cannot access CapCut project file: {path.name}") from exc
        return files

    def _read_json(self, path: Path) -> dict[str, Any]:
        for attempt in range(MAX_STABLE_READ_ATTEMPTS):
            try:
                before = path.stat()
                if before.st_size > MAX_PROJECT_JSON_BYTES:
                    raise ProjectAccessError(
                        "CapCut project JSON exceeds the "
                        f"{MAX_PROJECT_JSON_BYTES}-byte safety limit."
                    )
                raw = path.read_bytes()
                after = path.stat()
            except FileNotFoundError as exc:
                raise ProjectAccessError(f"CapCut project file disappeared: {path.name}") from exc
            except PermissionError as exc:
                raise ProjectAccessError(
                    f"Permission denied reading CapCut project file: {path.name}"
                ) from exc
            except OSError as exc:
                raise ProjectAccessError(f"Cannot read CapCut project file: {path.name}") from exc
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                if attempt + 1 < MAX_STABLE_READ_ATTEMPTS:
                    continue
                raise ConcurrentProjectChangeError(
                    f"CapCut project file changed while being read: {path.name}"
                )
            try:
                value = json.loads(raw.decode("utf-8-sig"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ProjectIntegrityError(
                    f"CapCut project file is not valid UTF-8 JSON: {path.name}"
                ) from exc
            if not isinstance(value, dict):
                raise ProjectIntegrityError(
                    f"CapCut project file must contain a JSON object: {path.name}"
                )
            return value
        raise ConcurrentProjectChangeError(f"Could not obtain a stable read of {path.name}.")

    @staticmethod
    def _material_signature(draft: dict[str, Any]) -> tuple[tuple[str, str, str, object], ...]:
        materials = draft.get("materials")
        if not isinstance(materials, dict):
            raise ProjectIntegrityError("Timeline mirror must contain a materials object.")
        signature: list[tuple[str, str, str, object]] = []
        for group in ("videos", "audios", "images", "texts"):
            rows = materials.get(group, [])
            if not isinstance(rows, list):
                raise ProjectIntegrityError(f"Timeline mirror material group {group!r} is invalid.")
            for row in rows:
                if not isinstance(row, dict):
                    raise ProjectIntegrityError(
                        f"Timeline mirror material group {group!r} is invalid."
                    )
                signature.append(
                    (
                        group,
                        str(row.get("id", "")),
                        str(row.get("path", "")),
                        row.get("duration"),
                    )
                )
        return tuple(sorted(signature))

    @staticmethod
    def _fingerprint(files: dict[str, Path]) -> str:
        try:
            return fingerprint_files("capcut-desktop-draft-v1", files)
        except FileNotFoundError as exc:
            raise ProjectAccessError(
                "A relevant CapCut project file disappeared during fingerprinting."
            ) from exc
        except PermissionError as exc:
            raise ProjectAccessError(
                "Permission denied while fingerprinting CapCut project files."
            ) from exc
        except OSError as exc:
            raise ProjectAccessError("CapCut project files could not be fingerprinted.") from exc
