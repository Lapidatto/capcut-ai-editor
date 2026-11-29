import json
from pathlib import Path

from typer.testing import CliRunner

from video_editor.cli.main import app

runner = CliRunner()


def test_help_lists_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "doctor" in result.stdout
    assert "version" in result.stdout


def test_version() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == "0.1.0"


def test_doctor_json_is_valid() -> None:
    result = runner.invoke(app, ["doctor", "--json"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert "platform" in payload
    assert "capcut" in payload
    assert "readiness" in payload
    assert "operation_id" in payload
    assert "operation_id=" in result.stderr


def test_doctor_human_readable_output() -> None:
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "AI Video Editor environment" in result.stdout
    assert "Readiness" in result.stdout


def test_doctor_custom_config_and_cli_workspace_override(tmp_path: Path, monkeypatch) -> None:
    custom = tmp_path / "custom.toml"
    custom.write_text('[workspace]\ndirectory = "file-workspace"\n', encoding="utf-8")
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
    assert payload["configuration"]["source"] == "custom+local"
    assert payload["configuration"]["capcut_version"] == "9.9.0"
    assert "INFO" not in result.stdout


def test_doctor_invalid_custom_config_returns_clear_error(
    tmp_path: Path,
) -> None:
    custom = tmp_path / "invalid.toml"
    custom.write_text('[integrations.capcut]\nexecution_mode = "online"\n', encoding="utf-8")
    result = runner.invoke(app, ["doctor", "--config", str(custom)])
    assert result.exit_code == 2
    assert "execution_mode" in result.stderr
