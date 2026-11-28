"""Editor-independent protocols for project integrations."""

from __future__ import annotations

from typing import Protocol

from video_editor.core.models.capabilities import CapabilityReport
from video_editor.core.models.project import ProjectReference, ProjectSelector, ProjectSnapshot


class ProjectReader(Protocol):
    """Read and inspect editor projects without exposing editor-specific data."""

    def discover_projects(self) -> list[ProjectReference]: ...

    def resolve_project(self, selector: ProjectSelector) -> ProjectReference: ...

    def inspect_project(self, reference: ProjectReference) -> ProjectSnapshot: ...

    def read_project(self, reference: ProjectReference) -> ProjectSnapshot: ...

    def get_capabilities(self, reference: ProjectReference | None = None) -> CapabilityReport: ...
