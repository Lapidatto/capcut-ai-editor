# AI Video Editor

## Overview

AI Video Editor is a local, extensible engine for video editing automation. It exposes reusable technical capabilities to interfaces and AI agents. Silence removal is one possible use of its generic editing engine; it does not define the project's overall scope.

## Architecture

The Python engine owns deterministic media operations, validation, project handling, safety, and structured results. Skills will describe editing strategies and compose engine capabilities. The CLI is one entry point; business logic stays outside it. See [docs/architecture.md](docs/architecture.md).

## Current Capabilities

- `version`: show the package version.
- `doctor`: inspect the operating system, external tools, CapCut installation, workspace, and project-directory access without writing to projects.
- `doctor --json`: emit structured diagnostic output.
- `projects` and `inspect --json`: discover and read projects supported by the observed CapCut schema.
- `capabilities --json`: report supported, unavailable, and unverified operations.
- `probe-media --media <file> --json`: inspect local streams and timestamps with FFprobe.
- `analyze-silence --media <file> --profile balanced --json`: detect silence using FFmpeg.
- `analyze-silence --project <name> --json`: map media silence intervals onto supported 1x timeline segments.
- `plan-cuts --project <name> --remove 5:8 --remove 15:18 --json`: plan generic removals in original timeline seconds.
- `plan-cuts --project <name> --analysis <file> --padding-before 0.15 --padding-after 0.15 --json`: plan cuts from an existing TASK-003 analysis.
- `apply-cuts --project <name> --plan <file> --dry-run --json`: validate without writing; omit `--dry-run` to apply.
- MCP STDIO server exposing the same application capabilities as six local tools; see [MCP setup](docs/mcp-setup.md).

Silence profiles are deterministic amplitude thresholds, not editorial judgments. Analysis is read-only. Cut plans use original timeline microseconds, are aligned inward to complete frames, and reconstruct the kept segments with Ripple Delete. Editing requires a verified constant step across the source video's presentation timestamps; unknown or variable timing is blocked. The CapCut offline writer currently limits itself to the locally observed schema and exact build 9.9.0.4252, requires CapCut closed and an eligible single-video 1x project, and backs up only the three project JSON files it changes. It never writes source media. General write compatibility remains `NOT_VERIFIED`; the user separately confirmed manual validation of TASK-005 without specifying its build/schema scenario. The TASK-006 MCP STDIO server is implemented and pending user validation.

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

See `AGENTS.md` for the current policy. Automated tests and quality tools are run only when explicitly requested.

## CLI Usage

```powershell
uv run video-editor version
uv run video-editor doctor
uv run video-editor doctor --json
```

The CLI also provides `projects`, `inspect`, `snapshot`, `capabilities`,
`probe-media`, `analyze-silence`, `plan-cuts`, `apply-cuts`, and
`remove-silence`. The unified command can preview a silence-removal operation
or carry it through to the existing guarded CapCut writer:

```powershell
uv run video-editor remove-silence --project "Project name" --dry-run --json
uv run video-editor remove-silence --project "Project name" --json
```

Choose one project selector (`--project`, `--project-id`, or `--project-path`).
Optional controls are `--profile conservative|balanced|dynamic`, `--threshold`
(dBFS), `--min-silence`, `--padding-before`, and `--padding-after` (seconds),
`--audio-stream-index`, `--max-removal-ratio` (0.1–0.7), `--timeout`, tool
overrides, `--dry-run`, and `--json`. The default profile is balanced. A successful
write reports removed duration, cuts, segment counts, backup ID, and structural
validation. No detected or removable silence returns `NO_CHANGES` without a
backup. Silencedetect is an amplitude heuristic; inspect the preview and final
result. Product writer compatibility remains `NOT_VERIFIED` pending user checks
in CapCut; use only an eligible project and close CapCut before applying.

Explicit
`--remove` values are `start:end` seconds measured against the original
timeline; repeated options accept multiple intervals. Plans are JSON files and
must be applied to the same project fingerprint and media identity. A backup
and transaction record are created under the configured workspace before any
write. A partial write is restored when project hashes still match; otherwise
the command returns `RECOVERY_REQUIRED` and preserves the backup. See the
[project snapshot contract](docs/contracts/project-snapshot.md),
[schema observations](docs/research/capcut-project-schema.md), and
[compatibility notes](docs/compatibility.md).

## Validation

The user performs functional validation on projects they select. Automated tests
and quality tools are not part of ordinary implementation or runtime use; see
`AGENTS.md` for the current development policy.

## CapCut Compatibility

Read-only inspection is available for the observed schema. General product writer compatibility remains `NOT_VERIFIED`; the user's TASK-005 validation is recorded separately without broadening that status. Live editing is `NOT_VERIFIED`. See [docs/compatibility.md](docs/compatibility.md) and [the research spike](docs/research/capcut-integration-spike.md).

## Security

Original media and CapCut project files must remain untouched by diagnostics and tests. Unknown project formats must not be written. CapCut is never terminated automatically. See [AGENTS.md](AGENTS.md).

## Configuration

Configuration layers merge in this order (later values override earlier ones): bundled `config/default.toml`, ignored machine-local `config/local.toml`, optional `--config` TOML, environment variables, then explicit CLI options. Supported environment overrides include `VIDEO_EDITOR_WORKSPACE`, `CAPCUT_PROJECTS_DIR`, `CAPCUT_VERSION`, `FFMPEG_PATH`, and `FFPROBE_PATH`. If no projects folder is configured, discovery checks the modern CapCut drafts folder and the legacy `CapCut Drafts` folder for local projects. Relative configured paths resolve from the current working directory. The `doctor` command accepts matching explicit overrides. See [docs/development.md](docs/development.md).

The local configuration may identify the installed CapCut version. This is a user-reported value unless independently read from the application; it does not establish adapter compatibility.

## Project Status

TASK-001 through TASK-004.1 are implemented; general CapCut product-writer compatibility remains unverified. The user confirmed manual validation of TASK-005, but did not specify the exact build/schema/project scenario. TASK-006 adds a local MCP server and remains pending user validation. See the [TASK-005 report](docs/tasks/TASK-005-REPORT.md), [TASK-006 report](docs/tasks/TASK-006-REPORT.md), prior reports, [compatibility notes](docs/compatibility.md), and [integration spike](docs/research/capcut-integration-spike.md).
