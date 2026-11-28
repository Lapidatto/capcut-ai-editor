"""Application exceptions with actionable messages."""


class VideoEditorError(Exception):
    """Base class for expected application errors."""


class ConfigurationError(VideoEditorError):
    """Raised when application configuration is invalid."""


class DependencyNotFoundError(VideoEditorError):
    """Raised when a required external executable is unavailable."""


class ProjectNotFoundError(VideoEditorError):
    """Raised when a requested project path does not exist."""
