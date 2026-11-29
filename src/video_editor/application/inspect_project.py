"""Project selection and inspection use cases."""

from video_editor.core.contracts import ProjectReader
from video_editor.core.models.capabilities import CapabilityReport
from video_editor.core.models.project import ProjectSelector, ProjectSnapshot


def inspect_project(reader: ProjectReader, selector: ProjectSelector) -> ProjectSnapshot:
    """Resolve exactly one project and return a normalized, read-only snapshot."""
    reference = reader.resolve_project(selector)
    return reader.inspect_project(reference)


def read_project_snapshot(reader: ProjectReader, selector: ProjectSelector) -> ProjectSnapshot:
    """Read the normalized snapshot through the generic project-reader contract."""
    reference = reader.resolve_project(selector)
    return reader.read_project(reference)


def get_project_capabilities(
    reader: ProjectReader, selector: ProjectSelector | None = None
) -> CapabilityReport:
    """Return adapter capabilities, scoped to a project when one is selected."""
    reference = reader.resolve_project(selector) if selector is not None else None
    if reference is not None:
        inspect = reader.inspect_project(reference)
        return inspect.available_capabilities
    return reader.get_capabilities()
