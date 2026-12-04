"""Conservative offline CapCut process and installed-build checks."""

from __future__ import annotations

import ctypes
import platform
from pathlib import Path
from typing import Literal

import psutil

CapCutProcessState = Literal["CLOSED", "OPEN", "UNKNOWN"]
VALIDATED_CAPCUT_BUILDS = frozenset({"9.9.0.4252"})


def capcut_process_state() -> tuple[CapCutProcessState, tuple[str, ...]]:
    names: list[str] = []
    try:
        for process in psutil.process_iter(["name"]):
            name = process.info.get("name")
            if name and name.casefold() in {"capcut.exe", "capcut"}:
                names.append(name)
    except psutil.Error:
        return "UNKNOWN", tuple(sorted(set(names)))
    return ("OPEN", tuple(sorted(set(names)))) if names else ("CLOSED", ())


class _FixedFileInfo(ctypes.Structure):
    _fields_ = [
        (name, ctypes.c_uint32)
        for name in (
            "dwSignature",
            "dwStrucVersion",
            "dwFileVersionMS",
            "dwFileVersionLS",
            "dwProductVersionMS",
            "dwProductVersionLS",
            "dwFileFlagsMask",
            "dwFileFlags",
            "dwFileOS",
            "dwFileType",
            "dwFileSubtype",
            "dwFileDateMS",
            "dwFileDateLS",
        )
    ]


def _file_version(path: Path) -> str | None:
    if platform.system() != "Windows":
        return None
    try:
        version_api = ctypes.WinDLL("version", use_last_error=True)
        size_query = version_api.GetFileVersionInfoSizeW
        size_query.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
        size_query.restype = ctypes.c_uint32
        size = size_query(str(path), None)
        if size == 0:
            return None
        buffer = ctypes.create_string_buffer(size)
        get_info = version_api.GetFileVersionInfoW
        get_info.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        get_info.restype = ctypes.c_int
        if not get_info(str(path), 0, size, buffer):
            return None
        value = ctypes.c_void_p()
        length = ctypes.c_uint32()
        query = version_api.VerQueryValueW
        query.argtypes = [
            ctypes.c_void_p,
            ctypes.c_wchar_p,
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_uint32),
        ]
        query.restype = ctypes.c_int
        if not query(
            buffer, "\\", ctypes.byref(value), ctypes.byref(length)
        ) or length.value < ctypes.sizeof(_FixedFileInfo):
            return None
        fixed = ctypes.cast(value, ctypes.POINTER(_FixedFileInfo)).contents
        major, minor = fixed.dwFileVersionMS >> 16, fixed.dwFileVersionMS & 0xFFFF
        build, revision = fixed.dwFileVersionLS >> 16, fixed.dwFileVersionLS & 0xFFFF
        return f"{major}.{minor}.{build}.{revision}"
    except (AttributeError, OSError, ValueError):
        return None


def installed_capcut_build() -> str | None:
    """Read the file version from one unambiguous local CapCut installation."""
    apps_directory = Path.home() / "AppData" / "Local" / "CapCut" / "Apps"
    try:
        candidates = [path / "CapCut.exe" for path in apps_directory.iterdir() if path.is_dir()]
    except OSError:
        return None
    versions = {_file_version(path) for path in candidates if path.is_file()}
    versions.discard(None)
    return next(iter(versions)) if len(versions) == 1 else None
