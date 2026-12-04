"""Editor-independent, serializable project, media, and editing models."""

from video_editor.core.models.audio import (
    AudioStream,
    MediaProbeResult,
    SilenceAnalysisResult,
    SilenceDetectionConfig,
    SilenceInterval,
    TimelineSilenceInterval,
    VideoStream,
)
from video_editor.core.models.capabilities import (
    CapabilityReport,
    CapabilityResult,
    CapabilityStatus,
)
from video_editor.core.models.editing import (
    CutPlan,
    EditOperationResult,
    KeepSegment,
    MediaIdentity,
    RemoveInterval,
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
    "AudioStream",
    "CapabilityReport",
    "CapabilityResult",
    "CapabilityStatus",
    "CutPlan",
    "DetectedFeature",
    "EditOperationResult",
    "KeepSegment",
    "MediaAsset",
    "MediaIdentity",
    "MediaProbeResult",
    "ProjectCompatibility",
    "ProjectReference",
    "ProjectSelector",
    "ProjectSnapshot",
    "RemoveInterval",
    "SilenceAnalysisResult",
    "SilenceDetectionConfig",
    "SilenceInterval",
    "TimelineSegment",
    "TimelineSilenceInterval",
    "TimelineSnapshot",
    "TimelineTrack",
    "VideoStream",
]
