import json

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


def test_doctor_human_readable_output() -> None:
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "AI Video Editor environment" in result.stdout
