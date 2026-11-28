# AI Video Editor

## Overview

AI Video Editor is a local, extensible engine for video editing automation. It exposes reusable technical capabilities to interfaces and AI agents. Silence removal is a planned first editing capability; it does not define the project's overall scope.

## Architecture

The Python engine owns deterministic media operations, validation, project handling, safety, and structured results. Skills will describe editing strategies and compose engine capabilities. The CLI is one entry point; business logic stays outside it. See [docs/architecture.md](docs/architecture.md).

## Current Capabilities

- `version`: show the package version.
- `doctor`: inspect the operating system, external tools, and CapCut installation without writing to projects.
- `doctor --json`: emit structured diagnostic output.

## Planned Capabilities

Audio and speech analysis, silence detection, segment and timeline editing, captions, visual edits, effects, transitions, multitrack work, and export. These are not implemented yet.

## Requirements

- Windows is the initial target.
- Python 3.12 and `uv` are required for the declared environment.
- FFmpeg and FFprobe are optional system tools diagnosed by `doctor`.
- CapCut Desktop is the initial editor integration target.

## Installation

Install Python 3.12 and `uv`, then run:

```powershell
uv sync --locked
uv run video-editor --help
```

## Development

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

## CLI Usage

```powershell
uv run video-editor version
uv run video-editor doctor
uv run video-editor doctor --json
```

## Testing

Tests are divided by unit, integration, contract, and end-to-end markers. The initial unit suite does not require CapCut or FFmpeg.

## CapCut Compatibility

Status: `NOT_VERIFIED`. No safe live or offline project-writing integration has been validated. Diagnostics are read-only. See [docs/compatibility.md](docs/compatibility.md) and [the research spike](docs/research/capcut-integration-spike.md).

## Security

Original media and CapCut project files must remain untouched by diagnostics and tests. Unknown project formats must not be written. CapCut is never terminated automatically. See [AGENTS.md](AGENTS.md).

## Project Status

Bootstrap foundation is in progress. Environment-specific limitations and validation results are recorded in [docs/tasks/TASK-001-REPORT.md](docs/tasks/TASK-001-REPORT.md).
