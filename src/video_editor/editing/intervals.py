"""Parsing helpers for explicit timeline coordinates."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from video_editor.core.errors import InvalidCutIntervalError
from video_editor.core.models.editing import RemoveInterval

MICROSECONDS_PER_SECOND = Decimal(1_000_000)


def seconds_to_microseconds(value: Decimal | str | int | float) -> int:
    try:
        seconds = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise InvalidCutIntervalError("Cut coordinates must be finite seconds values.") from exc
    if not seconds.is_finite():
        raise InvalidCutIntervalError("Cut coordinates must be finite seconds values.")
    return int((seconds * MICROSECONDS_PER_SECOND).to_integral_value(rounding=ROUND_HALF_UP))


def parse_remove_interval(value: str, *, reason: str = "explicit") -> RemoveInterval:
    parts = value.split(":")
    if len(parts) != 2:
        raise InvalidCutIntervalError("Intervals must use start:end seconds syntax.")
    start_us = seconds_to_microseconds(parts[0])
    end_us = seconds_to_microseconds(parts[1])
    if start_us < 0 or end_us <= start_us:
        raise InvalidCutIntervalError(
            "Removal interval must have a non-negative start and positive duration."
        )
    return RemoveInterval(
        start_us=start_us,
        end_us=end_us,
        duration_us=end_us - start_us,
        reason=reason,
    )
