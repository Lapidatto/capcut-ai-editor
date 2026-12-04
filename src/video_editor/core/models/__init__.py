"""Editor-independent, serializable project models."""

from video_editor.core.models.capabilities import (
    CapabilityReport,
    CapabilityResult,
    CapabilityStatus,
)
from video_editor.core.models.media import MediaAsset
from video_editor.core.models.project import (
    DetectedFeature,
    ProjectCompatibility,
    ProjectReference,
    ProjectSelector,
    ProjectSnapshot,
)
from video_editor.core.models.timeline import (
    TimelineSegment,
    TimelineSnapshot,
    TimelineTrack,
)

__all__ = [
    "CapabilityReport",
    "CapabilityResult",
    "CapabilityStatus",
    "DetectedFeature",
    "MediaAsset",
    "ProjectCompatibility",
    "ProjectReference",
    "ProjectSelector",
    "ProjectSnapshot",
    "TimelineSegment",
    "TimelineSnapshot",
    "TimelineTrack",
]
from video_editor.core.models.audio import (
    AudioStream,
    MediaProbeResult,
    SilenceAnalysisResult,
    SilenceDetectionConfig,
    SilenceInterval,
    TimelineSilenceInterval,
    VideoStream,
)

__all__ = [
    "AudioStream",
    "MediaProbeResult",
    "SilenceAnalysisResult",
    "SilenceDetectionConfig",
    "SilenceInterval",
    "TimelineSilenceInterval",
    "VideoStream",
]
