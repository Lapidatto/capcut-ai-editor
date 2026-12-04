# AI Video Editor

## Overview

AI Video Editor is a local, extensible engine for video editing automation. It exposes reusable technical capabilities to interfaces and AI agents. Silence removal is a planned first editing capability; it does not define the project's overall scope.

## Architecture

The Python engine owns deterministic media operations, validation, project handling, safety, and structured results. Skills will describe editing strategies and compose engine capabilities. The CLI is one entry point; business logic stays outside it. See [docs/architecture.md](docs/architecture.md).

## Current Capabilities

- `version`: show the package version.
- `doctor`: inspect the operating system, external tools, CapCut installation, workspace, and project-directory access without writing to projects.
- `doctor --json`: emit structured diagnostic output.
- `projects` and `inspect --json`: discover and read projects supported by the observed CapCut schema.
- `capabilities --json`: report read support and unavailable editing operations.
- `probe-media --media <file> --json`: inspect local streams and timestamps with FFprobe.
- `analyze-silence --media <file> --profile balanced --json`: detect silence using FFmpeg.
- `analyze-silence --project <name> --json`: map media silence intervals onto supported 1x timeline segments.

Silence profiles are deterministic amplitude thresholds, not editorial judgments. Results include raw source intervals; configured padding is reported but does not change those intervals. Both commands are read-only. Silence removal, project writes, live editing, and MCP are not implemented.

## Planned Capabilities

Speech analysis, segment and timeline editing, captions, visual edits, effects, transitions, multitrack work, and export. These are not implemented yet.

## Requirements

- Windows is the initial target.
- Python 3.12 and `uv` are required for the declared environment.
- FFmpeg and FFprobe are optional system tools diagnosed by `doctor`.
- CapCut Desktop is the initial editor integration target.

## Installation

Install Python 3.12 and `uv`, then run:

```powershell
uv sync --locked
uv run --locked video-editor --help
```

If `uv` is installed as a Python module but is not on the shell `PATH`, use `python -m uv --version`, `python -m uv sync --locked`, and `python -m uv run --locked ...`. See [development setup](docs/development.md) for the official Windows installation link.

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

The CLI also provides read-only `projects`, `inspect`, `snapshot`,
`capabilities`, `probe-media`, and `analyze-silence` commands. See the
[project snapshot contract](docs/contracts/project-snapshot.md) and
[schema observations](docs/research/capcut-project-schema.md). TASK-002 does
not write CapCut projects; live editing compatibility remains unverified.

## Testing

Tests are divided by unit, integration, contract, and end-to-end markers. Unit tests do not require CapCut or FFmpeg; local integration checks use generated media and disposable projects.

## CapCut Compatibility

Read-only inspection is validated for the observed schema against disposable local projects. Production writing is `NOT_IMPLEMENTED`; live editing is `NOT_VERIFIED`. The separate offline cut POC does not establish product writing compatibility. See [docs/compatibility.md](docs/compatibility.md) and [the research spike](docs/research/capcut-integration-spike.md).

## Security

Original media and CapCut project files must remain untouched by diagnostics and tests. Unknown project formats must not be written. CapCut is never terminated automatically. See [AGENTS.md](AGENTS.md).

## Configuration

Configuration layers merge in this order (later values override earlier ones): bundled `config/default.toml`, ignored machine-local `config/local.toml`, optional `--config` TOML, environment variables, then explicit CLI options. Supported environment overrides include `VIDEO_EDITOR_WORKSPACE`, `CAPCUT_PROJECTS_DIR`, `CAPCUT_VERSION`, `FFMPEG_PATH`, and `FFPROBE_PATH`. Relative paths resolve from the current working directory. The `doctor` command accepts matching explicit overrides. See [docs/development.md](docs/development.md).

The local configuration may identify the installed CapCut version. This is a user-reported value unless independently read from the application; it does not establish adapter compatibility.

## Project Status

Bootstrap hardening, the read-only TASK-002 project reader, and read-only TASK-003 media inspection and silence analysis are implemented. Production project writing, timeline mutation, and live editing are not implemented. See the [TASK-001.1 report](docs/tasks/TASK-001.1-REPORT.md), [TASK-002 report](docs/tasks/TASK-002-REPORT.md), [TASK-003 report](docs/tasks/TASK-003-REPORT.md), [compatibility notes](docs/compatibility.md), and [integration spike](docs/research/capcut-integration-spike.md).
