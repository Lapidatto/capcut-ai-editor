from __future__ import annotations

import pytest

from video_editor.core.errors import CapCutProjectOpenError, CapCutStateUnknownError
from video_editor.integrations.capcut import writer as writer_module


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
