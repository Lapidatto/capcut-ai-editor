from __future__ import annotations

from pathlib import Path

import pytest
from tests.helpers.capcut import (
    FIXTURE_PROJECT,
    copy_project,
    read_json,
    read_mirrors,
    reader_for,
    tree_hashes,
    write_json,
    write_mirrors,
)

from video_editor.core.errors import (
    AmbiguousProjectError,
    ConcurrentProjectChangeError,
    InvalidProjectReferenceError,
    ProjectAccessError,
    ProjectIntegrityError,
    ProjectNotFoundError,
    UnsupportedSchemaError,
)
from video_editor.core.models.project import ProjectSelector
from video_editor.integrations.capcut.schema import detect_schema


def test_discovers_selects_inspects_and_fingerprints_without_writing(tmp_path: Path) -> None:
    root = tmp_path / "drafts with spaces"
    project = copy_project(root, "demo")
    reader = reader_for(root)
    before = tree_hashes(project)

    projects = reader.discover_projects()
    selected = reader.resolve_project(ProjectSelector(project_id="SYNTHETIC-PROJECT-001"))
    snapshot = reader.inspect_project(selected)

    assert len(projects) == 1
    assert selected.project_name == "Synthetic Single Clip"
    assert snapshot.timeline.duration_us == 3_000_000
    assert snapshot.timeline.segment_count == 1
    assert reader.compute_project_fingerprint(selected) == snapshot.project_fingerprint
    assert tree_hashes(project) == before


def test_discovery_skips_unrelated_and_reports_incomplete_projects(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    root.mkdir()
    (root / "unrelated").mkdir()
    incomplete = root / "incomplete"
    incomplete.mkdir()
    (incomplete / "draft_content.json").write_text("{}", encoding="utf-8")

    found = reader_for(root).discover_projects()

    assert len(found) == 1
    assert found[0].discovery_status == "MISSING_METADATA"


def test_empty_and_missing_roots(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    assert reader_for(empty).discover_projects() == []
    with pytest.raises(ProjectNotFoundError):
        reader_for(tmp_path / "missing").discover_projects()


def test_duplicate_names_are_ambiguous_and_id_is_unique(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    first = copy_project(root, "first")
    second = copy_project(root, "second")
    metadata = read_json(second / "draft_meta_info.json")
    metadata["draft_id"] = "synthetic-project-002"
    write_json(second / "draft_meta_info.json", metadata)
    reader = reader_for(root)

    with pytest.raises(AmbiguousProjectError):
        reader.resolve_project(ProjectSelector(project_name="Synthetic Single Clip"))
    assert (
        reader.resolve_project(ProjectSelector(project_id="synthetic-project-002")).project_path
        == second
    )
    assert first.exists()


def test_explicit_path_must_be_direct_child(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    nested = project / "Timelines" / "timeline-001"
    reader = reader_for(root)

    with pytest.raises(InvalidProjectReferenceError):
        reader.resolve_project(ProjectSelector(project_path=nested))


def test_explicit_path_outside_root_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    root.mkdir()
    outside = copy_project(tmp_path / "other-root")

    with pytest.raises(InvalidProjectReferenceError):
        reader_for(root).resolve_project(ProjectSelector(project_path=outside))


def test_corrupt_metadata_is_reported_and_not_selected(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    (project / "draft_meta_info.json").write_text("{broken", encoding="utf-8")
    reader = reader_for(root)

    assert reader.discover_projects()[0].discovery_status == "INVALID_METADATA"
    with pytest.raises(ProjectNotFoundError):
        reader.resolve_project(ProjectSelector(project_id="synthetic-project-001"))


def test_bom_metadata_is_supported(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    metadata_path = project / "draft_meta_info.json"
    metadata_path.write_text("\ufeff" + metadata_path.read_text(encoding="utf-8"), encoding="utf-8")

    assert reader_for(root).discover_projects()[0].project_id == "synthetic-project-001"


def test_unknown_schema_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    content = read_json(project / "draft_content.json")
    content.pop("tracks")
    write_mirrors(project, content)

    with pytest.raises(UnsupportedSchemaError):
        reader_for(root).inspect_project(reader_for(root).discover_projects()[0])


def test_mirror_divergence_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    primary, nested = read_mirrors(project)
    nested["duration"] += 1
    write_mirrors(project, primary, nested)

    with pytest.raises(ProjectIntegrityError, match="mirrors disagree"):
        reader_for(root).inspect_project(reader_for(root).discover_projects()[0])


def test_media_material_mirror_divergence_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    primary, nested = read_mirrors(project)
    nested["materials"]["videos"][0]["duration"] += 1
    write_mirrors(project, primary, nested)

    with pytest.raises(ProjectIntegrityError, match="media materials"):
        reader_for(root).inspect_project(reader_for(root).discover_projects()[0])


def test_timeline_folder_and_draft_id_must_match(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    source = project / "Timelines" / "timeline-001"
    destination = project / "Timelines" / "wrong-id"
    source.rename(destination)

    with pytest.raises(ProjectIntegrityError, match="must agree"):
        reader_for(root).inspect_project(reader_for(root).discover_projects()[0])


def test_changed_timeline_changes_fingerprint(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    reader = reader_for(root)
    reference = reader.discover_projects()[0]
    initial = reader.compute_project_fingerprint(reference)
    content = read_json(project / "draft_content.json")
    content["duration"] += 1
    write_mirrors(project, content)

    assert reader.compute_project_fingerprint(reference) != initial


def test_reader_rejects_fingerprint_change_during_inspection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "drafts"
    copy_project(root)
    reader = reader_for(root)
    reference = reader.discover_projects()[0]
    fingerprints = iter(("before", "after"))
    monkeypatch.setattr(reader, "_fingerprint", lambda _files: next(fingerprints))

    with pytest.raises(ConcurrentProjectChangeError):
        reader.inspect_project(reference)


def test_missing_nested_timeline_is_controlled(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    (project / "Timelines" / "timeline-001" / "draft_content.json").unlink()

    with pytest.raises(ProjectAccessError, match="exactly one nested"):
        reader_for(root).inspect_project(reader_for(root).discover_projects()[0])


def test_oversized_project_json_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    (project / "draft_content.json").write_bytes(b" " * (64 * 1024 * 1024 + 1))

    with pytest.raises(ProjectAccessError, match="safety limit"):
        reader_for(root).inspect_project(reader_for(root).discover_projects()[0])


def test_capabilities_keep_unvalidated_writer_and_live_editing_unverified(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root)
    reader = reader_for(root)
    reference = reader.discover_projects()[0]
    report = reader.get_capabilities(reference)
    statuses = {item.capability_name: item.status for item in report.capabilities}

    assert statuses["write_project"] == "NOT_VERIFIED"
    assert statuses["remove_intervals"] == "NOT_VERIFIED"
    assert statuses["live_editing"] == "NOT_VERIFIED"
    assert project.exists()


@pytest.mark.parametrize(
    "metadata,root_transform,nested_transform",
    [
        ({"draft_id": "", "draft_name": 7}, None, None),
        ({"draft_id": "id", "draft_name": "name"}, "bad", None),
        ({"draft_id": "id", "draft_name": "name"}, None, "bad"),
    ],
)
def test_schema_detection_gives_specific_reasons(
    metadata: dict, root_transform: str | None, nested_transform: str | None
) -> None:
    draft = read_json(FIXTURE_PROJECT / "draft_content.json")
    root = draft if root_transform is None else root_transform
    nested = draft if nested_transform is None else nested_transform

    detection = detect_schema(metadata, root, nested)

    assert detection.supported is False
    assert detection.schema_id is None
    assert detection.reasons
