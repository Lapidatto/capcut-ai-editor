from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from video_editor.core.errors import RecoveryRequiredError
from video_editor.core.models.editing import CutPlan, KeepSegment, MediaIdentity, RemoveInterval
from video_editor.core.models.project import ProjectReference
from video_editor.integrations.capcut import writer as writer_module
from video_editor.integrations.capcut.writer import CapCutProjectWriter


class _Reader:
    def __init__(self, reference: ProjectReference) -> None:
        self.reference = reference

    def resolve_project(self, _selector: object) -> ProjectReference:
        return self.reference


def test_dry_run_with_pending_recovery_preserves_journal_and_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "disposable-project"
    project.mkdir()
    original = project / "draft_content.json"
    original.write_text('{"unchanged":true}', encoding="utf-8")
    project_id = "dry-run-project"
    operation_dir = tmp_path / "transactions" / "capcut" / project_id / "interrupted"
    operation_dir.mkdir(parents=True)
    journal_path = operation_dir / "transaction.json"
    journal_path.write_text(
        json.dumps({"status": "WRITING", "project_path": str(project), "files": []}),
        encoding="utf-8",
    )
    journal_hash = hashlib.sha256(journal_path.read_bytes()).hexdigest()
    project_hash = hashlib.sha256(original.read_bytes()).hexdigest()
    media = tmp_path / "media.mp4"
    media.write_bytes(b"synthetic")
    reference = ProjectReference(
        editor="CapCut Desktop",
        project_id=project_id,
        project_name="disposable",
        project_path=project,
    )
    writer = object.__new__(CapCutProjectWriter)
    writer.reader = _Reader(reference)
    writer.settings = object()
    writer.workspace = tmp_path
    plan = CutPlan(
        plan_id=uuid4(),
        status="READY",
        project_id=project_id,
        project_name="disposable",
        project_fingerprint="baseline",
        original_duration_us=10_000_000,
        expected_duration_us=9_000_000,
        total_removed_us=1_000_000,
        frame_rate=Decimal("30"),
        remove_intervals=[
            RemoveInterval(start_us=1_000_000, end_us=2_000_000, duration_us=1_000_000)
        ],
        keep_segments=[
            KeepSegment(
                original_segment_id="s",
                segment_id="s",
                asset_id="a",
                source_start_us=0,
                source_duration_us=9_000_000,
                timeline_start_us=0,
                timeline_duration_us=9_000_000,
            )
        ],
        media_identity=MediaIdentity(
            canonical_path=media.resolve(),
            size_bytes=media.stat().st_size,
            modified_time_ns=media.stat().st_mtime_ns,
        ),
        max_removal_ratio=Decimal("0.7"),
    )
    monkeypatch.setattr(writer_module, "capcut_process_state", lambda: ("CLOSED", ()))

    with pytest.raises(RecoveryRequiredError, match="dry-run made no changes"):
        writer.apply(plan, dry_run=True)

    assert hashlib.sha256(journal_path.read_bytes()).hexdigest() == journal_hash
    assert hashlib.sha256(original.read_bytes()).hexdigest() == project_hash
    assert not (tmp_path / "backups").exists()
