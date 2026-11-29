"""Typer entry point for the video-editor command."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import typer
from rich.console import Console
from rich.table import Table

from video_editor import __version__
from video_editor.application.doctor import DiagnosticReport, run_doctor
from video_editor.core.config import SettingsOverrides, load_settings
from video_editor.core.errors import VideoEditorError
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
        local_config_path = Path(__file__).resolve().parents[3] / "config" / "local.toml"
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


def main() -> None:
    """Run the CLI and route interrupts to stderr."""
    try:
        app()
    except KeyboardInterrupt:
        stderr_console.print("Interrupted.")
        sys.exit(130)


if __name__ == "__main__":
    main()
