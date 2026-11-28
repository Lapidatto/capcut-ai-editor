"""Project listing use case independent of CapCut and the CLI."""

from video_editor.core.contracts import ProjectReader
from video_editor.core.models.project import ProjectReference


def list_projects(reader: ProjectReader) -> list[ProjectReference]:
    """Return projects discoverable by an editor adapter."""
    return reader.discover_projects()
