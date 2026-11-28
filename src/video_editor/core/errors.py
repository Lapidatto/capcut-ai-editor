"""Application exceptions with actionable messages."""


class VideoEditorError(Exception):
    """Base class for expected application errors."""


class ConfigurationError(VideoEditorError):
    """Raised when application configuration is invalid."""


class DependencyNotFoundError(VideoEditorError):
    """Raised when a required external executable is unavailable."""


class ProjectNotFoundError(VideoEditorError):
    """Raised when a requested project path does not exist."""


class AmbiguousProjectError(VideoEditorError):
    """Raised when a project selector matches multiple projects."""


class ProjectAccessError(VideoEditorError):
    """Raised when a project directory or file cannot be read safely."""


class InvalidProjectReferenceError(VideoEditorError):
    """Raised when a selected project path is outside the authorized root."""


class UnsupportedSchemaError(VideoEditorError):
    """Raised when project files do not match a supported CapCut structure."""


class ProjectIntegrityError(VideoEditorError):
    """Raised when project structures contain contradictory references."""


class ConcurrentProjectChangeError(VideoEditorError):
    """Raised when relevant project files change during inspection."""
