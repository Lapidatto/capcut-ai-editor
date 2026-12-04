import json
from pathlib import Path

import pytest
from tests.helpers.capcut import copy_project, tree_hashes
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
    assert "plan-cuts" in result.stdout
    assert "apply-cuts" in result.stdout


def test_plan_cuts_json_error_identifies_planning_operation() -> None:
    result = runner.invoke(app, ["plan-cuts", "--project", "disposable", "--json"])

    assert result.exit_code == 2
    payload = json.loads(result.stdout)
    assert payload["operation"] == "plan_cuts"
    assert payload["error_code"] == "INVALID_INPUT"


def test_apply_cuts_reports_invalid_cut_plan_json(tmp_path: Path) -> None:
    plan = tmp_path / "invalid-plan.json"
    plan.write_text("{}", encoding="utf-8")

    result = runner.invoke(
        app,
        ["apply-cuts", "--project", "disposable", "--plan", str(plan), "--json"],
    )

    assert result.exit_code == 2
    payload = json.loads(result.stdout)
    assert payload["operation"] == "apply_cuts"
    assert payload["error_code"] == "INVALID_CUT_PLAN"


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


def test_projects_and_inspect_json_read_disposable_capcut_project(
    tmp_path: Path,
) -> None:
    root = tmp_path / "drafts"
    project = copy_project(root, "copy with spaces")
    config = _write_isolated_config(tmp_path)
    before = tree_hashes(project)

    listed = runner.invoke(
        app,
        [
            "projects",
            "--json",
            "--config",
            str(config),
            "--capcut-projects-dir",
            str(root),
        ],
    )
    inspected = runner.invoke(
        app,
        [
            "inspect",
            "--project",
            "Synthetic Single Clip",
            "--json",
            "--config",
            str(config),
            "--capcut-projects-dir",
            str(root),
        ],
    )
    after = tree_hashes(project)

    assert listed.exit_code == 0
    assert json.loads(listed.stdout)[0]["project_name"] == "Synthetic Single Clip"
    assert inspected.exit_code == 0
    snapshot = json.loads(inspected.stdout)
    assert snapshot["timeline"]["duration_us"] == 3_000_000
    assert snapshot["timeline"]["segment_count"] == 1
    assert tree_hashes(project) == before == after


def test_inspect_json_returns_stable_error_code_and_clean_json(
    tmp_path: Path,
) -> None:
    root = tmp_path / "drafts"
    root.mkdir()
    config = _write_isolated_config(tmp_path)

    result = runner.invoke(
        app,
        [
            "inspect",
            "--project",
            "missing-project",
            "--json",
            "--config",
            str(config),
            "--capcut-projects-dir",
            str(root),
        ],
    )

    payload = json.loads(result.stdout)
    assert result.exit_code == 2
    assert payload["status"] == "error"
    assert payload["error_code"] == "PROJECT_NOT_FOUND"
    assert payload["operation_id"]
    assert "Traceback" not in result.stderr


def test_inspect_json_rejects_multiple_selectors_with_stable_code(tmp_path: Path) -> None:
    root = tmp_path / "drafts"
    root.mkdir()
    config = _write_isolated_config(tmp_path)

    result = runner.invoke(
        app,
        [
            "inspect",
            "--project",
            "name",
            "--project-id",
            "id",
            "--json",
            "--config",
            str(config),
            "--capcut-projects-dir",
            str(root),
        ],
    )

    assert result.exit_code == 2
    assert json.loads(result.stdout)["error_code"] == "INVALID_PROJECT_REFERENCE"
