# Development

## Environment

Use Python 3.12 and `uv`. The repository pins the interpreter minor version in `.python-version`; dependencies are declared in `pyproject.toml` and recorded in `uv.lock`.

```powershell
uv sync --locked
uv run --locked video-editor --help
```

If PowerShell reports that `uv` is not recognized, check `Get-Command uv` and the current shell's `PATH`. If `uv` is installed as a Python module, run `python -m uv --version` and use `python -m uv sync --locked` / `python -m uv run --locked ...`. Otherwise install it from the [official Windows instructions](https://docs.astral.sh/uv/getting-started/installation/). Do not change a machine-wide `PATH` to work around a missing command.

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
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src
uv run --locked pytest
uv run --locked pytest --cov=video_editor --cov-branch --cov-report=term-missing
```

CapCut-dependent tests must be marked and must use disposable projects. Never use production project files as test fixtures.
