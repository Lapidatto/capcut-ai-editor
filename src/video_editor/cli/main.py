"""Typer entry point for the video-editor command."""

from __future__ import annotations

import json
import logging
import sys
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from video_editor import __version__
from video_editor.application.doctor import run_doctor
from video_editor.core.config import load_settings
from video_editor.core.errors import VideoEditorError

app = typer.Typer(help="Local video editing automation engine.", no_args_is_help=True)
stderr_console = Console(stderr=True)


@app.command()
def version() -> None:
    """Show the installed package version."""
    typer.echo(__version__)


@app.command()
def doctor(
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
) -> None:
    """Inspect local tools and CapCut without changing project files."""
    try:
        report = run_doctor(load_settings())
    except VideoEditorError as exc:
        stderr_console.print(f"[red]Configuration error:[/red] {exc}")
        raise typer.Exit(code=2) from exc
    except Exception:
        logging.getLogger(__name__).exception("Unexpected doctor failure")
        stderr_console.print("[red]Unexpected diagnostic failure.[/red]")
        raise typer.Exit(code=1) from None

    if json_output:
        typer.echo(json.dumps(report, indent=2, ensure_ascii=False))
        return

    table = Table(title="AI Video Editor environment")
    table.add_column("Check")
    table.add_column("Result")
    table.add_row("Project", report["project_version"])
    table.add_row("Operating system", report["platform"]["system"])
    table.add_row("Python", report["platform"]["python"])
    table.add_row("FFmpeg", "available" if report["tools"]["ffmpeg"]["available"] else "not found")
    table.add_row(
        "FFprobe", "available" if report["tools"]["ffprobe"]["available"] else "not found"
    )
    table.add_row("CapCut", "installed" if report["capcut"]["installed"] else "not found")
    table.add_row("CapCut processes", ", ".join(report["capcut"]["processes_detected"]) or "none")
    table.add_row("Projects directory", report["capcut"]["projects_directory"] or "not configured")
    table.add_row(
        "Projects directory exists",
        "yes" if report["capcut"]["projects_directory_exists"] else "no",
    )
    Console().print(table)


def main() -> None:
    """Run the CLI and route unexpected messages away from JSON stdout."""
    try:
        app()
    except KeyboardInterrupt:
        stderr_console.print("Interrupted.")
        sys.exit(130)


if __name__ == "__main__":
    main()
