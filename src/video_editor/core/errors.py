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


class MediaNotFoundError(VideoEditorError):
    """Raised when a requested media file is unavailable."""


class InvalidMediaError(VideoEditorError):
    """Raised when FFprobe cannot identify valid media data."""


class MediaAudioNotFoundError(VideoEditorError):
    """Raised when the media contains no audio streams."""


class AmbiguousAudioStreamError(VideoEditorError):
    """Raised when several usable audio streams require explicit selection."""


class InvalidAudioStreamError(VideoEditorError):
    """Raised when the requested audio stream is missing or unusable."""


class FFmpegUnavailableError(VideoEditorError):
    """Raised when the configured FFmpeg executable cannot be found."""


class FFprobeUnavailableError(VideoEditorError):
    """Raised when the configured FFprobe executable cannot be found."""


class FFmpegExecutionError(VideoEditorError):
    """Raised when FFmpeg exits unsuccessfully or produces invalid events."""


class FFprobeExecutionError(VideoEditorError):
    """Raised when FFprobe exits unsuccessfully."""


class AudioAnalysisTimeoutError(VideoEditorError):
    """Raised when a media tool exceeds its execution timeout."""


class ProjectIncompatibleError(VideoEditorError):
    """Raised when a CapCut project is outside the supported audio-analysis MVP."""


class InvalidTemporalRangeError(VideoEditorError):
    """Raised when media or timeline coordinates are invalid or inconsistent."""


class UnsupportedPlaybackSpeedError(VideoEditorError):
    """Raised when a segment does not have a verified 1x playback speed."""


class UnsupportedAudioTimestampError(VideoEditorError):
    """Raised when audio timestamps cannot be mapped into media coordinates safely."""


class InvalidSilenceProfileError(VideoEditorError):
    """Raised when silence profile values are outside supported limits."""


class InvalidCutIntervalError(VideoEditorError):
    """Raised when a requested timeline removal interval is invalid."""


class InvalidCutPlanError(VideoEditorError):
    """Raised when a cut plan is malformed or internally inconsistent."""


class ProjectStateChangedError(VideoEditorError):
    """Raised when the project changed after a plan was created."""


class MediaStateChangedError(VideoEditorError):
    """Raised when the source media identity changed after planning."""


class CapCutProjectOpenError(VideoEditorError):
    """Raised when CapCut is running and direct offline writes are unsafe."""


class CapCutStateUnknownError(VideoEditorError):
    """Raised when the CapCut process state cannot be established safely."""


class RemovalLimitExceededError(VideoEditorError):
    """Raised when a requested operation removes too much timeline content."""


class EmptyTimelineNotAllowedError(VideoEditorError):
    """Raised when an edit would remove the complete timeline."""


class ProjectWriteError(VideoEditorError):
    """Raised when persisting a CapCut project failed."""


class ProjectValidationError(VideoEditorError):
    """Raised when the written project does not match the expected result."""


class BackupError(VideoEditorError):
    """Raised when a verified project backup cannot be prepared."""


class RecoveryRequiredError(VideoEditorError):
    """Raised when a partial edit could not be safely rolled back."""


class ProjectEditInProgressError(VideoEditorError):
    """Raised when another local operation holds the project's edit lock."""
