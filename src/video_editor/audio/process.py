"""Bounded, shell-free execution for local FFmpeg-family tools."""

from __future__ import annotations

import subprocess
import threading
import time
from dataclasses import dataclass, field
from typing import IO

MAX_STDOUT_BYTES = 8 * 1024 * 1024
MAX_STDERR_TAIL_BYTES = 64 * 1024
MAX_EVENT_LINE_BYTES = 16 * 1024
MAX_MATCHED_LINES = 100_000
MAX_MATCHED_EVENT_BYTES = 8 * 1024 * 1024
READ_CHUNK_BYTES = 8192


class CommandTimeout(Exception):
    """Raised after the child process exceeds its caller-supplied timeout."""


class CommandOutputLimit(Exception):
    """Raised when structured stdout exceeds its configured safety limit."""


class CommandEventLimit(Exception):
    """Raised when FFmpeg emits more silence event lines than supported."""


@dataclass
class CommandCapture:
    stdout: bytearray = field(default_factory=bytearray)
    stderr_tail: bytearray = field(default_factory=bytearray)
    matched_stderr_lines: list[str] = field(default_factory=list)
    stdout_overflow: bool = False
    event_overflow: bool = False
    matched_event_bytes: int = 0
    reader_errors: list[OSError] = field(default_factory=list)


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: bytes
    stderr_tail: str
    matched_stderr_lines: tuple[str, ...]
    elapsed_seconds: float


def _read_stdout(stream: IO[bytes], capture: CommandCapture, limit: int) -> None:
    try:
        while chunk := stream.read(READ_CHUNK_BYTES):
            remaining = limit - len(capture.stdout)
            if remaining > 0:
                capture.stdout.extend(chunk[:remaining])
            if len(chunk) > remaining:
                capture.stdout_overflow = True
    except OSError as exc:
        capture.reader_errors.append(exc)
    finally:
        stream.close()


def _read_stderr(stream: IO[bytes], capture: CommandCapture, event_match: str | None) -> None:
    pending = bytearray()
    try:
        while chunk := stream.read(READ_CHUNK_BYTES):
            capture.stderr_tail.extend(chunk)
            if len(capture.stderr_tail) > MAX_STDERR_TAIL_BYTES:
                del capture.stderr_tail[:-MAX_STDERR_TAIL_BYTES]
            if event_match is None:
                continue
            pending.extend(chunk)
            while b"\n" in pending:
                raw_line, _, rest = pending.partition(b"\n")
                pending = bytearray(rest)
                if event_match.encode("ascii") in raw_line:
                    if (
                        len(capture.matched_stderr_lines) >= MAX_MATCHED_LINES
                        or capture.matched_event_bytes + len(raw_line) > MAX_MATCHED_EVENT_BYTES
                    ):
                        capture.event_overflow = True
                    elif len(raw_line) <= MAX_EVENT_LINE_BYTES:
                        capture.matched_stderr_lines.append(
                            raw_line.decode("utf-8", errors="replace").strip("\r")
                        )
                        capture.matched_event_bytes += len(raw_line)
            if len(pending) > MAX_EVENT_LINE_BYTES:
                pending.clear()
        if pending and event_match is not None and event_match.encode("ascii") in pending:
            if (
                len(capture.matched_stderr_lines) >= MAX_MATCHED_LINES
                or capture.matched_event_bytes + len(pending) > MAX_MATCHED_EVENT_BYTES
            ):
                capture.event_overflow = True
            elif len(pending) <= MAX_EVENT_LINE_BYTES:
                capture.matched_stderr_lines.append(
                    pending.decode("utf-8", errors="replace").strip("\r")
                )
                capture.matched_event_bytes += len(pending)
    except OSError as exc:
        capture.reader_errors.append(exc)
    finally:
        stream.close()


def run_bounded_command(
    arguments: list[str],
    *,
    timeout_seconds: float,
    capture_stdout: bool,
    stdout_limit: int = MAX_STDOUT_BYTES,
    stderr_event_match: str | None = None,
) -> CommandResult:
    """Run a known local tool with bounded output and no shell interpretation."""
    capture = CommandCapture()
    started = time.monotonic()
    process = subprocess.Popen(
        arguments,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE if capture_stdout else subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        shell=False,
    )
    threads: list[threading.Thread] = []
    if process.stdout is not None:
        stdout_thread = threading.Thread(
            target=_read_stdout, args=(process.stdout, capture, stdout_limit), daemon=True
        )
        stdout_thread.start()
        threads.append(stdout_thread)
    if process.stderr is None:
        process.kill()
        raise OSError("Subprocess stderr pipe could not be created.")
    stderr_thread = threading.Thread(
        target=_read_stderr, args=(process.stderr, capture, stderr_event_match), daemon=True
    )
    stderr_thread.start()
    threads.append(stderr_thread)
    timed_out = False
    try:
        process.wait(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        timed_out = True
        process.kill()
        process.wait()
    finally:
        for thread in threads:
            thread.join()
    if timed_out:
        raise CommandTimeout(f"Child process exceeded {timeout_seconds:g} seconds.")
    if capture.stdout_overflow:
        raise CommandOutputLimit(f"Child process stdout exceeded {stdout_limit} bytes.")
    if capture.event_overflow:
        raise CommandEventLimit(f"Child process exceeded {MAX_MATCHED_LINES} event lines.")
    if capture.reader_errors:
        raise capture.reader_errors[0]
    return CommandResult(
        returncode=process.returncode,
        stdout=bytes(capture.stdout),
        stderr_tail=capture.stderr_tail.decode("utf-8", errors="replace"),
        matched_stderr_lines=tuple(capture.matched_stderr_lines),
        elapsed_seconds=time.monotonic() - started,
    )
