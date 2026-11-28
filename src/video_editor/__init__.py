"""Extensible local video editing automation engine."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("ai-video-editor")
except PackageNotFoundError:
    __version__ = "0.1.0"
