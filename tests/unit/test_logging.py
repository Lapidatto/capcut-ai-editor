from __future__ import annotations

import logging
from pathlib import Path

from video_editor.services.logging import configure_logging


def test_logging_persists_utf8_with_no_duplicate_handlers(tmp_path: Path, capsys) -> None:
    log_dir = tmp_path / "日志"
    first = configure_logging("INFO", log_dir)
    logger = logging.getLogger("video_editor.test")
    logger.info("operation_id=first command=doctor status=started café")
    second = configure_logging("DEBUG", log_dir)
    logger.info("operation_id=second command=doctor status=completed")

    assert first.file_available is True
    assert second.file_available is True
    assert len(logging.getLogger("video_editor").handlers) == 2
    contents = (log_dir / "video-editor.log").read_text(encoding="utf-8")
    assert "operation_id=first" in contents
    assert "café" in contents
    assert "operation_id=second" in contents
    assert "operation_id=second" in capsys.readouterr().err


def test_logging_permission_failure_keeps_stderr_handler(monkeypatch, tmp_path: Path) -> None:
    def denied(*_args, **_kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "mkdir", denied)
    setup = configure_logging("INFO", tmp_path / "blocked")
    assert setup.file_available is False
    assert setup.log_path is None
    assert setup.error == "PermissionError"
    assert len(logging.getLogger("video_editor").handlers) == 1
