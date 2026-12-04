"""Application use case for read-only media inspection."""

from pathlib import Path

from video_editor.audio.ffprobe import probe_media
from video_editor.core.models.audio import MediaProbeResult


def inspect_media(
    media_path: Path,
    *,
    ffprobe_executable: str = "ffprobe",
    timeout_seconds: float = 60,
) -> MediaProbeResult:
    return probe_media(
        media_path,
        executable=ffprobe_executable,
        timeout_seconds=timeout_seconds,
    )
