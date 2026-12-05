"""Bounded discovery and deterministic selection of CapCut projects."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from video_editor.core.errors import (
    AmbiguousProjectError,
    InvalidProjectReferenceError,
    ProjectAccessError,
    ProjectNotFoundError,
)
from video_editor.core.models.project import ProjectReference, ProjectSelector

META_FILE = "draft_meta_info.json"
CONTENT_FILE = "draft_content.json"


def default_projects_directory() -> Path | None:
    """Find a populated CapCut drafts root among known local layouts."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return None
    app_data = Path(local_app_data) / "CapCut"
    candidates = (
        app_data / "User Data" / "Projects" / "com.lveditor.draft",
        app_data / "CapCut Drafts",
    )
    for candidate in candidates:
        try:
            with os.scandir(candidate) as entries:
                for entry in entries:
                    if not entry.is_dir(follow_symlinks=False):
                        continue
                    if (Path(entry.path) / META_FILE).is_file() or (
                        Path(entry.path) / CONTENT_FILE
                    ).is_file():
                        return candidate
        except OSError:
            continue
    # Preserve the documented modern location as the diagnostic fallback when
    # neither known layout currently contains a recognizable draft.
    return candidates[0]


def effective_projects_directory(configured: Path | None) -> Path | None:
    """Prefer the configured path and use the Windows candidate as a fallback."""
    return configured if configured is not None else default_projects_directory()


def _read_metadata(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw.decode("utf-8-sig"))
    except FileNotFoundError as exc:
        raise ProjectNotFoundError(f"Project metadata file was not found: {path.name}") from exc
    except PermissionError as exc:
        raise ProjectAccessError(
            f"Permission denied reading project metadata: {path.name}"
        ) from exc
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProjectAccessError(f"Project metadata is unreadable: {path.name}") from exc
    if not isinstance(value, dict):
        raise ProjectAccessError(f"Project metadata has an unsupported structure: {path.name}")
    return value


def _candidate_reference(directory: Path) -> ProjectReference:
    metadata_path = directory / META_FILE
    if not metadata_path.is_file():
        status = "MISSING_METADATA"
        project_id = None
        project_name = directory.name
        updated_at = None
        created_at = None
    else:
        try:
            metadata = _read_metadata(metadata_path)
        except ProjectAccessError:
            status = "INVALID_METADATA"
            project_id = None
            project_name = directory.name
            updated_at = None
            created_at = None
        else:
            project_id = _nonempty_string(metadata.get("draft_id"))
            project_name = _nonempty_string(metadata.get("draft_name")) or directory.name
            updated_at = _optional_timestamp(metadata.get("tm_draft_modified"))
            created_at = _optional_timestamp(metadata.get("tm_draft_create"))
            status = "AVAILABLE" if project_id else "MISSING_PROJECT_ID"

    if not (directory / CONTENT_FILE).is_file():
        status = "MISSING_TIMELINE"
    return ProjectReference(
        editor="CapCut Desktop",
        project_id=project_id,
        project_name=project_name,
        project_path=directory.resolve(strict=False),
        created_at=created_at,
        updated_at=updated_at,
        source_version=None,
        discovery_status=status,
    )


def _nonempty_string(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _optional_timestamp(value: object) -> str | None:
    if isinstance(value, (str, int)) and not isinstance(value, bool):
        return str(value)
    return None


def discover_projects(projects_directory: Path | None) -> list[ProjectReference]:
    """Enumerate immediate draft directories without scanning media or subtrees."""
    if projects_directory is None:
        raise ProjectAccessError(
            "CapCut project directory is not configured and the Windows default is unavailable."
        )
    root = projects_directory.expanduser().resolve(strict=False)
    try:
        if not root.exists():
            raise ProjectNotFoundError(f"CapCut project directory does not exist: {root}")
        if not root.is_dir():
            raise ProjectAccessError(f"CapCut project path is not a directory: {root}")
        with os.scandir(root) as entries:
            candidates = [
                Path(entry.path)
                for entry in entries
                if entry.is_dir(follow_symlinks=False) and not entry.is_symlink()
            ]
    except PermissionError as exc:
        raise ProjectAccessError(
            f"Permission denied listing CapCut project directory: {root}"
        ) from exc
    except OSError as exc:
        raise ProjectAccessError(f"Cannot list CapCut project directory: {root}") from exc

    references: list[ProjectReference] = []
    for candidate in sorted(candidates, key=lambda path: (path.name.casefold(), path.name)):
        try:
            has_metadata = (candidate / META_FILE).is_file()
            has_content = (candidate / CONTENT_FILE).is_file()
        except OSError:
            continue
        if has_metadata or has_content:
            references.append(_candidate_reference(candidate))
    return references


def resolve_project(
    projects_directory: Path | None,
    selector: ProjectSelector,
    known_projects: list[ProjectReference] | None = None,
) -> ProjectReference:
    """Resolve exactly one name, ID, or authorized project path."""
    if selector.project_path is not None:
        if projects_directory is None:
            raise InvalidProjectReferenceError(
                "A configured project root is required to authorize an explicit project path."
            )
        root = projects_directory.expanduser().resolve(strict=False)
        try:
            candidate = selector.project_path.expanduser().resolve(strict=True)
        except (FileNotFoundError, OSError) as exc:
            raise ProjectNotFoundError(
                "The selected project path does not exist or is unreadable."
            ) from exc
        if not candidate.is_dir() or candidate.parent != root:
            raise InvalidProjectReferenceError(
                "The selected project must be an immediate, non-symlink child "
                "of the configured project root."
            )
        try:
            if selector.project_path.is_symlink():
                raise InvalidProjectReferenceError("Symbolic-link project paths are not supported.")
        except OSError as exc:
            raise ProjectAccessError("Could not validate the selected project path.") from exc
        return _candidate_reference(candidate)

    projects = (
        known_projects if known_projects is not None else discover_projects(projects_directory)
    )
    if selector.project_id is not None:
        matches = [
            project
            for project in projects
            if project.project_id is not None
            and project.project_id.casefold() == selector.project_id.casefold()
        ]
    else:
        requested = selector.project_name or ""
        matches = [
            project
            for project in projects
            if (project.project_name or "").casefold() == requested.casefold()
        ]

    if not matches:
        kind = "ID" if selector.project_id is not None else "name"
        raise ProjectNotFoundError(f"No CapCut project matched the requested {kind}.")
    if len(matches) > 1:
        raise AmbiguousProjectError(
            "Multiple CapCut projects match this selector. Select a project "
            "by its unique ID or path."
        )
    return matches[0]
