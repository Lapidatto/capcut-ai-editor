"""Utilities for creating isolated synthetic CapCut project test copies."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from video_editor.core.config import SettingsOverrides, load_settings
from video_editor.integrations.capcut.reader import CapCutProjectReader

FIXTURE_PROJECT = (
    Path(__file__).resolve().parents[1] / "fixtures" / "capcut" / "sanitized" / "valid_single_clip"
)


def copy_project(projects_root: Path, project_name: str = "synthetic-project") -> Path:
    """Copy the sanitized fixture beneath a temporary projects root."""
    projects_root.mkdir(parents=True, exist_ok=True)
    destination = projects_root / project_name
    shutil.copytree(FIXTURE_PROJECT, destination)
    return destination


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError("Synthetic test JSON must contain an object.")
    return value


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def read_mirrors(project_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    root = read_json(project_path / "draft_content.json")
    nested = read_json(project_path / "Timelines" / str(root["id"]) / "draft_content.json")
    return root, nested


def write_mirrors(
    project_path: Path,
    root: dict[str, Any],
    nested: dict[str, Any] | None = None,
) -> None:
    nested_path = project_path / "Timelines" / str(root["id"]) / "draft_content.json"
    write_json(project_path / "draft_content.json", root)
    write_json(nested_path, nested if nested is not None else root)


def reader_for(projects_root: Path) -> CapCutProjectReader:
    settings = load_settings(
        overrides=SettingsOverrides(
            workspace=projects_root / "workspace",
            capcut_projects_directory=projects_root,
        )
    )
    return CapCutProjectReader(settings)


def tree_hashes(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            result[path.relative_to(root).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    return result
