from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import psutil
import pytest

from video_editor.application import doctor as doctor_module
from video_editor.application.doctor import (
    _capcut_installation,
    _default_projects_directory,
    _process_check,
    _projects_check,
    _tool_check,
    _version_check,
    _workspace_check,
    run_doctor,
)
from video_editor.core.config import SettingsOverrides, load_settings


def _settings(tmp_path: Path, projects: Path | None = None):
    return load_settings(
        overrides=SettingsOverrides(
            workspace=tmp_path / "workspace",
            capcut_projects_directory=projects,
        )
    )


def _hash_tree(path: Path) -> dict[str, str]:
    return {
        item.relative_to(path).as_posix(): hashlib.sha256(item.read_bytes()).hexdigest()
        for item in path.rglob("*")
        if item.is_file()
    }


def test_tool_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor_module.shutil, "which", lambda _name: None)
    result = _tool_check("missing-ffmpeg")
    assert result.status == "NOT_DETECTED"
    assert result.executable_found is False
    assert result.executed is False


def test_invalid_tool_name_resolution_is_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor_module.shutil, "which", Mock(side_effect=ValueError))
    result = _tool_check("bad executable")
    assert result.status == "FAILED"
    assert result.error_type == "ValueError"


@pytest.mark.parametrize(
    "stdout,stderr,version",
    [
        ("ffmpeg version 8.0\nconfiguration: private/path", "", "ffmpeg version 8.0"),
        ("", "ffprobe version 7.1\nCopyright", "ffprobe version 7.1"),
    ],
)
def test_tool_executes_and_reads_version_from_either_stream(
    monkeypatch: pytest.MonkeyPatch,
    stdout: str,
    stderr: str,
    version: str,
) -> None:
    executable = "C:/Media Tools/Áudio/ffmpeg.exe"
    run = Mock(return_value=subprocess.CompletedProcess([], 0, stdout, stderr))
    monkeypatch.setattr(doctor_module.shutil, "which", lambda _name: executable)
    monkeypatch.setattr(doctor_module.subprocess, "run", run)

    result = _tool_check("ffmpeg")

    assert result.status == "PASSED"
    assert result.path == executable
    assert result.version == version
    assert run.call_args.args[0] == [executable, "-version"]
    assert run.call_args.kwargs["timeout"] == 8
    assert run.call_args.kwargs["shell"] is False


def test_tool_nonzero_exit_is_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor_module.shutil, "which", lambda _name: "ffmpeg.exe")
    monkeypatch.setattr(
        doctor_module.subprocess,
        "run",
        lambda *_args, **_kwargs: subprocess.CompletedProcess([], 7, "", "invalid executable"),
    )
    result = _tool_check("ffmpeg")
    assert result.status == "FAILED"
    assert result.executed is True
    assert result.exit_code == 7
    assert result.version is None


def test_tool_empty_output_does_not_index_empty_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor_module.shutil, "which", lambda _name: "ffmpeg.exe")
    monkeypatch.setattr(
        doctor_module.subprocess,
        "run",
        lambda *_args, **_kwargs: subprocess.CompletedProcess([], 0, "", ""),
    )
    result = _tool_check("ffmpeg")
    assert result.status == "WARNING"
    assert result.executed is True
    assert result.version is None


@pytest.mark.parametrize(
    "failure,expected_type",
    [
        (subprocess.TimeoutExpired("ffmpeg", timeout=8), "TimeoutExpired"),
        (PermissionError("denied"), "PermissionError"),
        (OSError("cannot start"), "OSError"),
    ],
)
def test_tool_execution_failures_are_not_false_positives(
    monkeypatch: pytest.MonkeyPatch, failure: Exception, expected_type: str
) -> None:
    monkeypatch.setattr(doctor_module.shutil, "which", lambda _name: "ffmpeg.exe")

    def fail(*_args, **_kwargs):
        raise failure

    monkeypatch.setattr(doctor_module.subprocess, "run", fail)
    result = _tool_check("ffmpeg")
    assert result.status == "FAILED"
    assert result.executable_found is True
    assert result.executed is False
    assert result.error_type == expected_type


def test_projects_directory_read_check_never_changes_files(tmp_path: Path) -> None:
    project = tmp_path / "AI_EDITOR_TEST_001"
    project.mkdir()
    (project / "draft_content.json").write_text('{"synthetic":true}', encoding="utf-8")
    (project / "dummy-media.bin").write_bytes(b"synthetic fixture")
    before = _hash_tree(project)

    result = _projects_check(project)

    assert result.directory.status == "PASSED"
    assert result.readable is True
    assert result.writable is True
    assert _hash_tree(project) == before


def test_projects_directory_missing_and_invalid_paths(tmp_path: Path) -> None:
    missing = _projects_check(tmp_path / "missing")
    file_path = tmp_path / "not-a-directory"
    file_path.write_text("fixture", encoding="utf-8")
    not_directory = _projects_check(file_path)
    assert missing.directory.status == "NOT_DETECTED"
    assert not_directory.directory.status == "FAILED"


def test_projects_directory_permission_denied(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    project = tmp_path / "projects"
    project.mkdir()
    monkeypatch.setattr(doctor_module.os, "scandir", Mock(side_effect=PermissionError))
    result = _projects_check(project)
    assert result.directory.status == "FAILED"
    assert result.readable is False


def test_projects_directory_os_error_and_unconfigured(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    project = tmp_path / "projects"
    project.mkdir()
    monkeypatch.setattr(doctor_module.os, "scandir", Mock(side_effect=OSError("io")))
    failed = _projects_check(project)
    unconfigured = _projects_check(None)
    assert failed.directory.status == "FAILED"
    assert unconfigured.directory.status == "NOT_DETECTED"
    assert unconfigured.effective_path is None


def test_workspace_absent_uses_writable_parent_without_creating_it(
    tmp_path: Path,
) -> None:
    workspace_path = tmp_path / "not-created" / "workspace"
    report, writable = _workspace_check(workspace_path)
    assert report.directory.status == "PASSED"
    assert report.exists is False
    assert report.creation_base == str(tmp_path)
    assert writable is True
    assert not workspace_path.exists()


def test_workspace_parent_that_is_a_file_has_no_creation_base(tmp_path: Path) -> None:
    parent_file = tmp_path / "not-a-directory"
    parent_file.write_text("fixture", encoding="utf-8")
    report, writable = _workspace_check(parent_file / "workspace")
    assert report.directory.status == "FAILED"
    assert report.disk_space.status == "FAILED"
    assert report.creation_base is None
    assert writable is False


def test_workspace_file_and_permission_denial(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    workspace_file = tmp_path / "workspace-file"
    workspace_file.write_text("fixture", encoding="utf-8")
    file_report, file_writable = _workspace_check(workspace_file)
    assert file_report.directory.status == "FAILED"
    assert file_writable is False

    workspace_dir = tmp_path / "workspace-dir"
    workspace_dir.mkdir()
    monkeypatch.setattr(doctor_module.os, "access", lambda *_args: False)
    denied_report, denied_writable = _workspace_check(workspace_dir)
    assert denied_report.directory.status == "FAILED"
    assert denied_writable is False


def test_capcut_installation_detected_from_known_user_location(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    exe = tmp_path / "CapCut" / "Apps" / "CapCut.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"synthetic executable marker")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("ProgramFiles", "")
    result, path = _capcut_installation()
    assert result.status == "PASSED"
    assert path == exe


def test_capcut_installation_not_detected(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("ProgramFiles", "")
    result, path = _capcut_installation()
    assert result.status == "NOT_DETECTED"
    assert path is None


def test_capcut_installation_tries_next_location_after_os_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    local_root = tmp_path / "local"
    program_root = tmp_path / "programs"
    exe = program_root / "CapCut" / "Apps" / "CapCut.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"fixture")
    monkeypatch.setenv("LOCALAPPDATA", str(local_root))
    monkeypatch.setenv("ProgramFiles", str(program_root))
    original_is_file = Path.is_file

    def is_file(path: Path) -> bool:
        if path == local_root / "CapCut" / "Apps" / "CapCut.exe":
            raise OSError("denied")
        return original_is_file(path)

    monkeypatch.setattr(Path, "is_file", is_file)
    result, path = _capcut_installation()
    assert result.status == "PASSED"
    assert path == exe


def test_process_check_reports_capcut_without_terminating_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminate = Mock()
    process = SimpleNamespace(info={"name": "CapCut.exe"}, terminate=terminate)
    monkeypatch.setattr(doctor_module.psutil, "process_iter", lambda _attrs: [process])
    result, names = _process_check()
    assert result.status == "WARNING"
    assert names == ["CapCut.exe"]
    terminate.assert_not_called()


def test_process_check_permission_failure_is_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(_attrs):
        raise psutil.AccessDenied(pid=2)

    monkeypatch.setattr(doctor_module.psutil, "process_iter", denied)
    result, names = _process_check()
    assert result.status == "WARNING"
    assert names == []


def test_default_projects_directory_uses_config_then_platform_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = _settings(tmp_path, tmp_path / "configured drafts")
    configured = _default_projects_directory(settings)
    assert configured == (tmp_path / "configured drafts").resolve()

    settings = _settings(tmp_path)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    default = _default_projects_directory(settings)
    assert default == tmp_path / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
    monkeypatch.delenv("LOCALAPPDATA")
    assert _default_projects_directory(settings) is None


def test_version_unknown_remains_not_verified() -> None:
    assert _version_check(None).status == "NOT_VERIFIED"


def test_doctor_reports_readiness_and_preserves_project_hashes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    project = tmp_path / "AI_EDITOR_TEST_001"
    project.mkdir()
    (project / "timeline.json").write_text('{"tracks":[]}', encoding="utf-8")
    (project / "media.bin").write_bytes(b"source media placeholder")
    before = _hash_tree(project)
    settings = _settings(tmp_path, project)

    monkeypatch.setattr(
        doctor_module,
        "_capcut_installation",
        lambda: (
            doctor_module.CheckResult(status="PASSED", message="synthetic CapCut"),
            None,
        ),
    )
    monkeypatch.setattr(
        doctor_module,
        "_process_check",
        lambda: (doctor_module.CheckResult(status="PASSED", message="closed"), []),
    )
    monkeypatch.setattr(
        doctor_module,
        "_tool_check",
        lambda executable: doctor_module.ToolDiagnostic(
            status="NOT_DETECTED",
            message="missing synthetic tool",
            executable=executable,
            executable_found=False,
            executed=False,
        ),
    )

    report = run_doctor(settings, "test-operation", True, "synthetic")

    assert report.operation_id == "test-operation"
    assert report.overall_status == "WARNING"
    assert report.readiness.development_ready is True
    assert report.readiness.media_analysis_ready is False
    assert report.readiness.project_inspection_ready is True
    assert report.readiness.project_editing_ready is False
    assert report.capcut.compatibility == "NOT_VERIFIED"
    assert report.capcut.version_value is None
    assert report.capcut.cut_planning_implemented is True
    assert report.capcut.offline_writer_implemented is True
    assert report.capcut.production_write_ready is False
    assert report.capcut.projects.readable is True
    assert _hash_tree(project) == before
    assert {item.name for item in project.iterdir()} == {"timeline.json", "media.bin"}


def test_run_doctor_handles_workspace_disk_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(doctor_module.shutil, "disk_usage", Mock(side_effect=OSError("denied")))
    report, writable = _workspace_check(tmp_path / "workspace")
    assert report.directory.status == "PASSED"
    assert report.disk_space.status == "FAILED"
    assert writable is True


def test_doctor_readiness_reflects_missing_workspace_tools_and_reader(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = load_settings(
        overrides=SettingsOverrides(
            workspace=tmp_path / "workspace",
            capcut_projects_directory=tmp_path / "no drafts",
            execution_mode="live",
        )
    )
    monkeypatch.setattr(doctor_module.platform, "python_version", lambda: "3.10.2")
    monkeypatch.setattr(
        doctor_module.os,
        "access",
        lambda *_args: False,
    )
    monkeypatch.setattr(
        doctor_module,
        "_capcut_installation",
        lambda: (
            doctor_module.CheckResult(status="PASSED", message="installed"),
            None,
        ),
    )
    monkeypatch.setattr(
        doctor_module,
        "_process_check",
        lambda: (doctor_module.CheckResult(status="WARNING", message="incomplete"), []),
    )
    monkeypatch.setattr(
        doctor_module,
        "_tool_check",
        lambda executable: doctor_module.ToolDiagnostic(
            status="NOT_DETECTED",
            message="missing",
            executable=executable,
            executable_found=False,
            executed=False,
        ),
    )

    report = run_doctor(settings, "not-ready", False, "test")

    assert report.overall_status == "FAILED"
    assert report.readiness.development_ready is False
    assert report.readiness.media_analysis_ready is False
    assert report.readiness.project_inspection_ready is False
    assert report.readiness.project_editing_ready is False
    assert any("Python 3.12" in reason for reason in report.readiness.reasons["development_ready"])
    assert any(
        "NOT_VERIFIED" in reason for reason in report.readiness.reasons["project_editing_ready"]
    )
