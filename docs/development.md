# Development

## Environment

Use Python 3.12 and `uv`. The repository pins the interpreter minor version in `.python-version`; dependencies are declared in `pyproject.toml` and locked in `uv.lock` when the lock is generated.

```powershell
uv sync --locked
uv run video-editor --help
```

## Configuration

Defaults live in `config/default.toml`. An optional user-selected TOML file is not yet exposed in the CLI. Environment overrides take precedence over the default file:

1. Explicit CLI arguments (where supported).
2. `VIDEO_EDITOR_WORKSPACE`, `CAPCUT_PROJECTS_DIR`, `FFMPEG_PATH`, `FFPROBE_PATH`.
3. Configuration file.
4. Built-in defaults.

Paths are interpreted by the process; no global Windows environment variables are modified.

## Quality Commands

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv run pytest --cov=video_editor --cov-branch --cov-report=term-missing
```

CapCut-dependent tests must be marked and must use disposable projects. Never use production project files as test fixtures.
