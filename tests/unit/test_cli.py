import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from video_editor.application import doctor as doctor_module
from video_editor.cli.main import app

runner = CliRunner()


def _mock_doctor_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        doctor_module,
        "_tool_check",
        lambda executable: doctor_module.ToolDiagnostic(
            status="NOT_DETECTED",
            message="Synthetic external tool is unavailable.",
            executable=executable,
            executable_found=False,
            executed=False,
        ),
    )
    monkeypatch.setattr(
        doctor_module,
        "_capcut_installation",
        lambda: (
            doctor_module.CheckResult(status="NOT_DETECTED", message="Synthetic CapCut absence."),
            None,
        ),
    )
    monkeypatch.setattr(
        doctor_module,
        "_process_check",
        lambda: (
            doctor_module.CheckResult(status="PASSED", message="Synthetic closed process state."),
            [],
        ),
    )
    monkeypatch.setattr(doctor_module, "_default_projects_directory", lambda _settings: None)


def _write_isolated_config(tmp_path: Path) -> Path:
    config = tmp_path / "config.toml"
    workspace = (tmp_path / "workspace").as_posix()
    logs = (tmp_path / "logs").as_posix()
    config.write_text(
        f'[workspace]\ndirectory = "{workspace}"\n[logging]\ndirectory = "{logs}"\n',
        encoding="utf-8",
    )
    return config


def test_help_lists_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "doctor" in result.stdout
    assert "version" in result.stdout


def test_version() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == "0.1.0"


def test_doctor_json_is_valid(tmp_path: Path, monkeypatch) -> None:
    _mock_doctor_environment(monkeypatch)
    config = _write_isolated_config(tmp_path)
    result = runner.invoke(app, ["doctor", "--json", "--config", str(config)])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert "platform" in payload
    assert "capcut" in payload
    assert "readiness" in payload
    assert "operation_id" in payload
    assert "operation_id=" in result.stderr


def test_doctor_human_readable_output(tmp_path: Path, monkeypatch) -> None:
    _mock_doctor_environment(monkeypatch)
    config = _write_isolated_config(tmp_path)
    result = runner.invoke(app, ["doctor", "--config", str(config)])
    assert result.exit_code == 0
    assert "AI Video Editor environment" in result.stdout
    assert "Readiness" in result.stdout


def test_doctor_custom_config_and_cli_workspace_override(tmp_path: Path, monkeypatch) -> None:
    custom = tmp_path / "custom.toml"
    custom.write_text(
        f'[workspace]\ndirectory = "file-workspace"\n'
        f'[logging]\ndirectory = "{(tmp_path / "logs").as_posix()}"\n',
        encoding="utf-8",
    )
    _mock_doctor_environment(monkeypatch)
    monkeypatch.setenv("VIDEO_EDITOR_WORKSPACE", "environment-workspace")
    cli_workspace = tmp_path / "workspace with spaces"
    result = runner.invoke(
        app,
        [
            "doctor",
            "--json",
            "--config",
            str(custom),
            "--workspace",
            str(cli_workspace),
        ],
    )
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["configuration"]["workspace"] == str(cli_workspace.resolve())
    assert payload["configuration"]["source"] == "custom"
    assert payload["configuration"]["capcut_version"] is None
    assert "INFO" not in result.stdout


def test_doctor_invalid_custom_config_returns_clear_error(
    tmp_path: Path,
) -> None:
    custom = tmp_path / "invalid.toml"
    custom.write_text('[integrations.capcut]\nexecution_mode = "online"\n', encoding="utf-8")
    result = runner.invoke(app, ["doctor", "--config", str(custom)])
    assert result.exit_code == 2
    assert "execution_mode" in result.stderr
