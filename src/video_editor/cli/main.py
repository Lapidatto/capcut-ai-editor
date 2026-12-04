"""Typer entry point for the video-editor command."""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated, NoReturn
from uuid import uuid4

import typer
from rich.console import Console
from rich.table import Table

from video_editor import __version__
from video_editor.application.doctor import DiagnosticReport, run_doctor
from video_editor.application.inspect_project import (
    get_project_capabilities,
    read_project_snapshot,
)
from video_editor.application.inspect_project import (
    inspect_project as inspect_project_use_case,
)
from video_editor.application.list_projects import list_projects
from video_editor.core import config as config_module
from video_editor.core.config import SettingsOverrides, load_settings
from video_editor.core.errors import (
    AmbiguousProjectError,
    ConfigurationError,
    InvalidProjectReferenceError,
    ProjectAccessError,
    ProjectIntegrityError,
    ProjectNotFoundError,
    UnsupportedSchemaError,
    VideoEditorError,
)
from video_editor.core.models.project import ProjectReference, ProjectSelector, ProjectSnapshot
from video_editor.integrations.capcut.reader import CapCutProjectReader
from video_editor.services.logging import configure_logging

app = typer.Typer(help="Local video editing automation engine.", no_args_is_help=True)
stderr_console = Console(stderr=True)


@app.command()
def version() -> None:
    """Show the installed package version."""
    typer.echo(__version__)


def _render_report(report: DiagnosticReport) -> None:
    table = Table(title=f"AI Video Editor environment — {report.overall_status}")
    table.add_column("Check")
    table.add_column("Status")
    table.add_column("Details")
    for name, result in report.checks.items():
        detail = result.message
        if result.path:
            detail = f"{detail} ({result.path})"
        table.add_row(name, result.status, detail)
    Console().print(table)

    readiness = Table(title="Readiness")
    readiness.add_column("Capability")
    readiness.add_column("Ready")
    readiness.add_column("Reason")
    for name, ready in report.readiness.model_dump().items():
        if name == "reasons":
            continue
        reason = "; ".join(report.readiness.reasons[name]) or "All checked prerequisites passed."
        readiness.add_row(name.removesuffix("_ready"), "yes" if ready else "no", reason)
    Console().print(readiness)
    Console().print(
        f"CapCut {report.capcut.version_value or 'version unknown'}; "
        f"compatibility {report.capcut.compatibility}; "
        f"operation {report.operation_id}"
    )


@app.command()
def doctor(
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    workspace: Annotated[
        Path | None, typer.Option(help="Override the workspace directory.")
    ] = None,
    ffmpeg: Annotated[str | None, typer.Option(help="Override the FFmpeg executable.")] = None,
    ffprobe: Annotated[str | None, typer.Option(help="Override the FFprobe executable.")] = None,
    capcut_projects_dir: Annotated[
        Path | None,
        typer.Option("--capcut-projects-dir", help="Override CapCut projects directory."),
    ] = None,
    capcut_version: Annotated[
        str | None, typer.Option(help="Supply the CapCut app version shown by the editor.")
    ] = None,
    execution_mode: Annotated[
        str | None, typer.Option(help="CapCut mode: auto, offline, or live.")
    ] = None,
    log_level: Annotated[
        str | None, typer.Option(help="Logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL.")
    ] = None,
) -> None:
    """Inspect local tools, workspace, and CapCut without modifying project files."""
    operation_id = str(uuid4())
    try:
        overrides = SettingsOverrides(
            workspace=workspace,
            ffmpeg=ffmpeg,
            ffprobe=ffprobe,
            capcut_projects_directory=capcut_projects_dir,
            capcut_version=capcut_version,
            execution_mode=execution_mode.lower() if execution_mode else None,
            log_level=log_level.upper() if log_level else None,
        )
        settings = load_settings(config_path, overrides)
    except VideoEditorError as exc:
        stderr_console.print(f"[red]Configuration error:[/red] {exc}")
        raise typer.Exit(code=2) from exc
    except Exception:
        stderr_console.print("[red]Configuration error:[/red] Unexpected configuration failure.")
        raise typer.Exit(code=2) from None

    logging_setup = configure_logging(settings.logging.level, settings.logging.directory)
    logger = logging.getLogger("video_editor.cli")
    logger.info("operation_id=%s command=doctor status=started", operation_id)
    if not logging_setup.file_available:
        logger.warning(
            "operation_id=%s command=doctor file_logging=unavailable error_type=%s",
            operation_id,
            logging_setup.error,
        )
    try:
        local_config_path = config_module.machine_local_config_path()
        config_source = "custom" if config_path is not None else "default"
        if local_config_path.is_file():
            config_source += "+local"
        report = run_doctor(
            settings=settings,
            operation_id=operation_id,
            logging_file_available=logging_setup.file_available,
            config_source=config_source,
        )
    except Exception:
        logger.exception("operation_id=%s command=doctor status=failed", operation_id)
        stderr_console.print(
            f"[red]Unexpected diagnostic failure.[/red] operation_id={operation_id}"
        )
        raise typer.Exit(code=1) from None

    logger.info(
        "operation_id=%s command=doctor status=completed overall_status=%s",
        operation_id,
        report.overall_status,
    )
    if json_output:
        typer.echo(report.model_dump_json(indent=2))
    else:
        _render_report(report)


def _project_reader(
    config_path: Path | None,
    capcut_projects_dir: Path | None,
    command_name: str,
) -> CapCutProjectReader:
    settings = load_settings(
        config_path,
        SettingsOverrides(capcut_projects_directory=capcut_projects_dir),
    )
    if not settings.integrations.capcut.enabled:
        raise VideoEditorError("CapCut integration is disabled in the active configuration.")
    logging_setup = configure_logging(settings.logging.level, settings.logging.directory)
    logger = logging.getLogger("video_editor.cli")
    logger.info(
        "operation_id=%s command=%s status=started",
        str(uuid4()),
        command_name,
    )
    if not logging_setup.file_available:
        logger.warning(
            "command=%s file_logging=unavailable error_type=%s",
            command_name,
            logging_setup.error,
        )
    return CapCutProjectReader(settings)


def _emit_project_error(exc: Exception, json_output: bool) -> NoReturn:
    error_map: dict[type[Exception], tuple[str, str]] = {
        ConfigurationError: (
            "CONFIGURATION_INVALID",
            "The active application configuration is invalid.",
        ),
        ProjectNotFoundError: (
            "PROJECT_NOT_FOUND",
            "The requested CapCut project was not found.",
        ),
        AmbiguousProjectError: (
            "PROJECT_AMBIGUOUS",
            "More than one project matches; select it using its unique ID or path.",
        ),
        ProjectAccessError: (
            "PROJECT_ACCESS_DENIED",
            "Project files could not be read safely.",
        ),
        UnsupportedSchemaError: (
            "PROJECT_SCHEMA_UNSUPPORTED",
            "This CapCut project format is not supported by the reader.",
        ),
        ProjectIntegrityError: (
            "PROJECT_STATE_INCONSISTENT",
            "Project metadata and timeline files are inconsistent.",
        ),
        InvalidProjectReferenceError: (
            "INVALID_PROJECT_REFERENCE",
            "The project path is invalid or outside the configured project directory.",
        ),
        ValueError: (
            "INVALID_PROJECT_REFERENCE",
            "Select exactly one project using its name, ID, or authorized path.",
        ),
    }
    operation_id = str(uuid4())
    error_code, message = (
        "PROJECT_OPERATION_FAILED",
        "The project operation could not be completed.",
    )
    for error_type, error_details in error_map.items():
        if isinstance(exc, error_type):
            error_code, message = error_details
            break
    logging.getLogger("video_editor.cli").error(
        "operation_id=%s status=failed error_code=%s error_type=%s detail=%s",
        operation_id,
        error_code,
        type(exc).__name__,
        str(exc),
    )
    if json_output:
        typer.echo(
            json.dumps(
                {
                    "status": "error",
                    "error_code": error_code,
                    "message": message,
                    "operation_id": operation_id,
                },
                ensure_ascii=False,
            )
        )
    else:
        stderr_console.print(f"[red]{error_code}:[/red] {message} operation_id={operation_id}")
    raise typer.Exit(code=2) from exc


def _selector(
    project: str | None,
    project_id: str | None,
    project_path: Path | None,
) -> ProjectSelector:
    return ProjectSelector(
        project_name=project,
        project_id=project_id,
        project_path=project_path,
    )


def _render_projects(projects: Sequence[ProjectReference]) -> None:
    table = Table(title="CapCut projects")
    for column in ("Name", "Project ID", "Duration (µs)", "Path", "Discovery", "Readable"):
        table.add_column(column)
    for project in projects:
        table.add_row(
            project.project_name or "(unnamed)",
            project.project_id or "—",
            str(project.duration_us) if project.duration_us is not None else "—",
            str(project.project_path),
            project.discovery_status,
            "yes" if project.discovery_status == "AVAILABLE" else "no",
        )
    Console().print(table)


@app.command("projects")
def projects_command(
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    capcut_projects_dir: Annotated[
        Path | None, typer.Option("--capcut-projects-dir", help="Override the CapCut project root.")
    ] = None,
) -> None:
    """List CapCut drafts using bounded, read-only discovery."""
    try:
        reader = _project_reader(config_path, capcut_projects_dir, "projects")
        projects = list_projects(reader)
    except (VideoEditorError, ValueError) as exc:
        _emit_project_error(exc, json_output)
    if json_output:
        typer.echo(
            json.dumps(
                [item.model_dump(mode="json") for item in projects], ensure_ascii=False, indent=2
            )
        )
    else:
        _render_projects(projects)


def _inspect_options(
    reader: CapCutProjectReader,
    project: str | None,
    project_id: str | None,
    project_path: Path | None,
) -> ProjectSnapshot:
    return inspect_project_use_case(reader, _selector(project, project_id, project_path))


@app.command("inspect")
def inspect_command(
    project: Annotated[
        str | None, typer.Option("--project", help="Select an exact project name.")
    ] = None,
    project_id: Annotated[
        str | None, typer.Option("--project-id", help="Select a project ID.")
    ] = None,
    project_path: Annotated[
        Path | None, typer.Option("--project-path", help="Select a path under the configured root.")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    capcut_projects_dir: Annotated[
        Path | None, typer.Option("--capcut-projects-dir", help="Override the CapCut project root.")
    ] = None,
) -> None:
    """Inspect one CapCut project and its supported timeline structures."""
    try:
        reader = _project_reader(config_path, capcut_projects_dir, "inspect")
        snapshot = _inspect_options(reader, project, project_id, project_path)
    except (VideoEditorError, ValueError) as exc:
        _emit_project_error(exc, json_output)
    if json_output:
        typer.echo(snapshot.model_dump_json(indent=2))
    else:
        Console().print_json(snapshot.model_dump_json(indent=2))


@app.command("snapshot")
def snapshot_command(
    project: Annotated[
        str | None, typer.Option("--project", help="Select an exact project name.")
    ] = None,
    project_id: Annotated[
        str | None, typer.Option("--project-id", help="Select a project ID.")
    ] = None,
    project_path: Annotated[
        Path | None, typer.Option("--project-path", help="Select a path under the configured root.")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    capcut_projects_dir: Annotated[
        Path | None, typer.Option("--capcut-projects-dir", help="Override the CapCut project root.")
    ] = None,
) -> None:
    """Return a normalized read-only ProjectSnapshot."""
    try:
        reader = _project_reader(config_path, capcut_projects_dir, "snapshot")
        snapshot = read_project_snapshot(reader, _selector(project, project_id, project_path))
    except (VideoEditorError, ValueError) as exc:
        _emit_project_error(exc, json_output)
    if json_output:
        typer.echo(snapshot.model_dump_json(indent=2))
    else:
        Console().print_json(snapshot.model_dump_json(indent=2))


@app.command("capabilities")
def capabilities_command(
    project: Annotated[
        str | None, typer.Option("--project", help="Select an exact project name.")
    ] = None,
    project_id: Annotated[
        str | None, typer.Option("--project-id", help="Select a project ID.")
    ] = None,
    project_path: Annotated[
        Path | None, typer.Option("--project-path", help="Select a path under the configured root.")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    config_path: Annotated[
        Path | None, typer.Option("--config", help="Custom TOML configuration file.")
    ] = None,
    capcut_projects_dir: Annotated[
        Path | None, typer.Option("--capcut-projects-dir", help="Override the CapCut project root.")
    ] = None,
) -> None:
    """Report implemented, unsupported, and unverified CapCut capabilities."""
    try:
        reader = _project_reader(config_path, capcut_projects_dir, "capabilities")
        selector_values = (project, project_id, project_path)
        selected = any(value is not None for value in selector_values)
        if selected:
            report = get_project_capabilities(reader, _selector(project, project_id, project_path))
        else:
            report = reader.get_capabilities()
    except (VideoEditorError, ValueError) as exc:
        _emit_project_error(exc, json_output)
    if json_output:
        typer.echo(report.model_dump_json(indent=2))
    else:
        Console().print_json(report.model_dump_json(indent=2))


def main() -> None:
    """Run the CLI and route interrupts to stderr."""
    try:
        app()
    except KeyboardInterrupt:
        stderr_console.print("Interrupted.")
        sys.exit(130)


if __name__ == "__main__":
    main()
