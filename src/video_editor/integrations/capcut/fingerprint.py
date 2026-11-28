"""Deterministic, read-only fingerprints over relevant project JSON files."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

VOLATILE_KEYS = {"create_time", "update_time", "tm_draft_create", "tm_draft_modified"}


def _without_volatile_values(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _without_volatile_values(item)
            for key, item in sorted(value.items())
            if key not in VOLATILE_KEYS
        }
    if isinstance(value, list):
        return [_without_volatile_values(item) for item in value]
    return value


def _canonical_file_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    try:
        parsed = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return raw
    canonical = json.dumps(
        _without_volatile_values(parsed),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return canonical.encode("utf-8")


def fingerprint_files(schema_id: str, files: dict[str, Path]) -> str:
    """Hash sorted relative paths and canonical JSON content, excluding media."""
    digest = hashlib.sha256()
    digest.update(schema_id.encode("utf-8"))
    for relative_path, file_path in sorted(files.items()):
        content_digest = hashlib.sha256(_canonical_file_bytes(file_path)).hexdigest()
        digest.update(b"\0")
        digest.update(relative_path.replace("\\", "/").encode("utf-8"))
        digest.update(b"\0")
        digest.update(content_digest.encode("ascii"))
    return digest.hexdigest()
