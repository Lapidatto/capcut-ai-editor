# MCP Server Setup

The AI Video Editor exposes six local tools through the official Python MCP SDK over STDIO. The server calls the existing Python application use cases directly; it does not start the CLI. Read tools do not write projects. Editing tools are marked as destructive and default to `dry_run=true` where applicable. A write still uses the CapCut adapter's existing build, process, project-state, lock, backup, recovery, and validation safeguards.

## Install the project environment

Use the project Python environment. In the observed local setup it is Python 3.12.7 in `.venv`; the system Python 3.10.2 has `uv` installed as a module, while the `uv` command is not on the shell PATH. From the project root, run:

```powershell
python -m uv sync --locked
```

This installs the MCP SDK and project dependencies from `uv.lock`. If `python -m uv` is unavailable on another machine, install `uv` and use `uv sync --locked` instead. Confirm the `.venv\Scripts\python.exe` path exists after installation.

## Configure Codex Desktop

Open Codex Desktop MCP settings and add this server. Alternatively, add the following entry to the Codex `config.toml` MCP section. Replace `<PROJECT_ROOT>` with the absolute directory containing this repository; use forward slashes or escaped backslashes in TOML strings.

```toml
[mcp_servers.ai_video_editor]
command = "<PROJECT_ROOT>/.venv/Scripts/python.exe"
args = ["-m", "video_editor.mcp.server"]
cwd = "<PROJECT_ROOT>"
startup_timeout_sec = 30
tool_timeout_sec = 3600
default_tools_approval_mode = "writes"
```

Restart Codex Desktop after saving the configuration. Confirm `ai_video_editor` is connected and its tools are listed. The MCP server writes operational logs to the configured local log directory; STDOUT is reserved for the MCP protocol.

## Available tools

| Tool | Behavior |
| --- | --- |
| `list_projects` | Lists projects discovered under the configured CapCut drafts root. |
| `inspect_project` | Reads project/timeline/media metadata and reports restrictions. Provide exactly one selector. |
| `get_capabilities` | Reports engine and project-specific capability status. |
| `analyze_silence` | Detects silence and maps source intervals to the selected timeline; read-only. |
| `remove_silence` | Runs the unified silence workflow; defaults to a dry run. Set `dry_run=false` only for an explicitly authorized edit. |
| `remove_intervals` | Plans/applies explicit timeline intervals; defaults to a dry run. Intervals are in original timeline seconds. |

For selectors, use one of `project_name`, `project_id`, or `project_path`. Paths must resolve inside the configured CapCut drafts root. `remove_silence` accepts profile/threshold/minimum duration/padding/audio stream/removal ratio/timeout controls. `remove_intervals` takes an array of `{ "start_seconds": ..., "end_seconds": ... }` objects and optional `dry_run`.

## Suggested use

1. Call `list_projects`, then `inspect_project` for the chosen project.
2. Call `get_capabilities` or `analyze_silence` to understand restrictions and likely cuts.
3. Call `remove_silence` with its default dry run, or preview explicit intervals with `remove_intervals`.
4. Review returned intervals, warnings, and expected duration. To apply, close CapCut and make a separate edit call with `dry_run=false` only after the user authorizes it.
5. Review the returned status, operation ID, cut counts, backup information, and any recovery state; then open the project in CapCut and confirm the result manually.

The tool may refuse edits when the installed CapCut build, project schema, media, or running-process state is unsupported or uncertain. A dry run is not proof that a real write will be compatible. There is no live editing integration, rendering/export, or generic support for arbitrary CapCut project formats. General writer compatibility remains `NOT_VERIFIED` pending user validation.

## Troubleshooting

- **Server does not start:** run the installation command from the repository root, confirm `.venv\Scripts\python.exe`, and ensure `cwd` points to the repository.
- **No projects appear:** verify the configured project drafts root; use `doctor --json` and `projects --json` locally.
- **Project selection fails:** pass one exact selector and ensure the selected project is under the configured root.
- **Edit is blocked because CapCut is open:** close CapCut completely and retry after confirming the target project is eligible.
- **MCP connection is unavailable:** inspect Codex Desktop MCP connection details and the engine's local logs. Do not retry a write automatically after an unknown or recovery-required result; inspect its structured result first.
