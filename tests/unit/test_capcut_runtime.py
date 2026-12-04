from __future__ import annotations

from multiprocessing import get_context
from pathlib import Path
from typing import Any

import pytest

from video_editor.core.errors import (
    CapCutProjectOpenError,
    CapCutStateUnknownError,
    ProjectEditInProgressError,
)
from video_editor.integrations.capcut import writer as writer_module


def _second_process_lock_attempt(workspace: str, results: Any) -> None:
    try:
        with writer_module._project_lock(Path(workspace), "same-project"):
            results.put("acquired")
    except ProjectEditInProgressError:
        results.put("blocked")


def test_offline_write_guard_blocks_open_capcut(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(writer_module, "capcut_process_state", lambda: ("OPEN", ("CapCut.exe",)))

    with pytest.raises(CapCutProjectOpenError):
        writer_module._process_is_closed()


def test_offline_write_guard_blocks_unknown_process_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(writer_module, "capcut_process_state", lambda: ("UNKNOWN", ()))

    with pytest.raises(CapCutStateUnknownError):
        writer_module._process_is_closed()


def test_project_lock_rejects_a_second_operation(tmp_path) -> None:
    context = get_context("spawn")
    results = context.Queue()
    with writer_module._project_lock(tmp_path, "same-project"):
        process = context.Process(
            target=_second_process_lock_attempt,
            args=(str(tmp_path), results),
        )
        process.start()
        assert results.get(timeout=15) == "blocked"
        process.join(timeout=15)
        assert process.exitcode == 0

    with writer_module._project_lock(tmp_path, "same-project"):
        pass
