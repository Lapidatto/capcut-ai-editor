"""Minimal verified local backups for the project files an edit will replace."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from video_editor.core.errors import BackupError


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise BackupError("A required project file could not be hashed.") from exc
    return digest.hexdigest().upper()


def write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid4()}.tmp")
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    try:
        with temporary.open("wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise BackupError("A local transaction record could not be persisted.") from exc


def create_project_backup(
    *,
    project_path: Path,
    project_files: dict[str, Path],
    workspace: Path,
    project_id: str,
    operation_id: UUID,
) -> tuple[Path, dict[str, dict[str, int | str]]]:
    """Copy only files that the writer will replace, then verify every copy hash."""
    workspace.mkdir(parents=True, exist_ok=True)
    workspace_root = workspace.resolve(strict=True)
    backup_root = workspace_root / "backups" / "capcut" / project_id / str(operation_id)
    try:
        backup_root.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        raise BackupError("The project backup directory could not be created.") from exc
    entries: dict[str, dict[str, int | str]] = {}
    for relative, source in project_files.items():
        relative_path = Path(relative)
        if relative_path.is_absolute() or ".." in relative_path.parts or source.is_symlink():
            raise BackupError("The project file list contains an unsafe path.")
        source_resolved = source.resolve(strict=True)
        if not source_resolved.is_relative_to(project_path.resolve(strict=True)):
            raise BackupError("A project file escaped the selected project directory.")
        destination = backup_root / relative_path
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            before = source_resolved.stat()
            source_hash = sha256_file(source_resolved)
            shutil.copyfile(source_resolved, destination)
            shutil.copystat(source_resolved, destination)
            after = source_resolved.stat()
            backup_hash = sha256_file(destination)
        except OSError as exc:
            raise BackupError("A project file could not be copied into the backup.") from exc
        if (before.st_size, before.st_mtime_ns) != (
            after.st_size,
            after.st_mtime_ns,
        ) or source_hash != backup_hash:
            raise BackupError("The project backup did not match its source file.")
        entries[relative_path.as_posix()] = {
            "backup_path": destination.relative_to(workspace_root).as_posix(),
            "original_sha256": source_hash,
            "size_bytes": before.st_size,
        }
    return backup_root, entries
