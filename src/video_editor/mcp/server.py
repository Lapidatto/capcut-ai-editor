"""STDIO entrypoint for the local AI Video Editor MCP server."""

from __future__ import annotations

import logging

from mcp.server import MCPServer

from video_editor import __version__
from video_editor.core.config import load_settings
from video_editor.integrations.capcut.reader import CapCutProjectReader
from video_editor.integrations.capcut.writer import CapCutProjectWriter
from video_editor.mcp.tools import register_tools
from video_editor.services.logging import configure_logging


def create_server() -> MCPServer:
    """Build the MCP server and its local CapCut adapters without starting edits."""
    settings = load_settings()
    log_setup = configure_logging(settings.logging.level, settings.logging.directory)
    if not log_setup.file_available:
        logging.getLogger("video_editor.mcp").warning(
            "operation=server_start file_logging=unavailable error_type=%s",
            log_setup.error,
        )
    reader = CapCutProjectReader(settings)
    writer = CapCutProjectWriter(reader, settings)
    server = MCPServer(
        "AI Video Editor",
        version=__version__,
        instructions=(
            "Local video editing engine. Reading tools do not modify projects. Editing tools "
            "default to dry-run; set dry_run=false only when the user explicitly authorized edits."
        ),
    )
    register_tools(server, settings, reader, writer)
    return server


def main() -> None:
    """Run the server over STDIO, leaving stdout exclusively to MCP messages."""
    create_server().run(transport="stdio")


if __name__ == "__main__":
    main()
