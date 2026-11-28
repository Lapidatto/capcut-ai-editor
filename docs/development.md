# Development

## Environment

Use Python 3.12 and `uv`. The repository pins the interpreter minor version in `.python-version`; dependencies are declared in `pyproject.toml` and locked in `uv.lock` when the lock is generated.

```powershell
uv sync --locked
uv run video-editor --help
```

## Configuration

Defaults live in `config/default.toml`; optional machine-specific settings belong in ignored `config/local.toml`; a user-selected TOML file can be supplied with `doctor --config`:

1. Explicit CLI arguments.
2. Environment variables.
3. Custom TOML, when supplied.
4. Machine-local TOML, when present.
5. Packaged defaults.

Supported environment variables include `VIDEO_EDITOR_WORKSPACE`, `CAPCUT_PROJECTS_DIR`, `CAPCUT_VERSION`, `FFMPEG_PATH`, and `FFPROBE_PATH`. Config layers are merged field by field. Relative paths resolve from the current working directory; absolute paths are recommended for machine-specific values. No global Windows environment variables are modified. Unsafe project writes and non-local processing cannot be enabled through configuration.

## Quality Commands

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv run pytest --cov=video_editor --cov-branch --cov-report=term-missing
```

CapCut-dependent tests must be marked and must use disposable projects. Never use production project files as test fixtures.
