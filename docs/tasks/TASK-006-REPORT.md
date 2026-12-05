# TASK-006 — MCP Integration Report

## Status

**IMPLEMENTED / PENDING_USER_VALIDATION**

The MCP server and documentation are implemented. Functional validation in Codex Desktop and against user-selected CapCut projects remains pending. No project was edited in this task.

## Implemented

- Added the official Python MCP SDK as a locked runtime dependency and added `video-editor-mcp` package entry point.
- Added an STDIO server that constructs the configured reader/writer and registers six tools: `list_projects`, `inspect_project`, `get_capabilities`, `analyze_silence`, `remove_silence`, and `remove_intervals`.
- Tools call the existing application cases and CapCut adapter directly. MCP does not spawn CLI subprocesses or introduce a second editing engine.
- Read tools carry read-only annotations. Edit tools are marked destructive and default to dry-run. Existing writer process checks, schema/build checks, project lock, backup, transaction journal, recovery, media/fingerprint validation, and structured errors are retained.
- Added shared structured edit-error reporting for CLI/MCP, including operation/stage identifiers and truthful known/unknown project-change and recovery fields.
- Added writer preflight before expensive audio analysis in unified removal and reused one project snapshot when planning explicit cuts.
- Corrected dry-run reporting so planned cuts/removal and actual applied cuts/removal are distinguished, with predicted final duration marked as an estimate.
- Updated `doctor` to report MCP SDK availability and server implementation separately from CapCut writer compatibility.
- Corrected an MCP inspection name collision: the decorated MCP tool had shadowed the imported `inspect_project` use case, causing it to call itself with invalid arguments and then return a generic failure. The tool now calls the aliased application use case directly.
- Allowed a maximum one-microsecond source/timeline duration difference for a 1x segment, accounting for independent CapCut integer-microsecond rounding. Larger mismatches remain blocked. The same tolerance is enforced in normalized plans and writer preflight.
- Clamped mapped silence intervals to the selected segment's timeline bounds and recomputed the corresponding source end and duration, preventing a one-microsecond rounding remainder from generating an interval outside the original timeline.
- Capped mapped intervals against both the segment boundary and the global timeline duration, aligned analysis-time 1x tolerance with the writer's one-microsecond limit, merged timeline-adjacent silence fragments before applying speech padding, and made invalid-interval errors identify the timeline-bound problem.
- Recorded the user's confirmation that TASK-005 was manually validated, without inferring its CapCut build/schema scope or promoting general writer compatibility.
- Added [MCP setup and usage](../mcp-setup.md), updated architecture/compatibility/README documentation, and updated the TASK-005 report.

## Codex Desktop setup

The inspected environment has global Python 3.10.2 with `uv` 0.13.10 available as `python -m uv`, and the project virtual environment uses Python 3.12.7. The SDK is not installed in that virtual environment until dependencies are synced. From the repository root, install with:

```powershell
python -m uv sync --locked
```

Then add this to Codex `config.toml`, replacing `<PROJECT_ROOT>` with the repository's absolute path:

```toml
[mcp_servers.ai_video_editor]
command = "<PROJECT_ROOT>/.venv/Scripts/python.exe"
args = ["-m", "video_editor.mcp.server"]
cwd = "<PROJECT_ROOT>"
startup_timeout_sec = 30
tool_timeout_sec = 3600
default_tools_approval_mode = "writes"
```

Restart Codex Desktop and confirm the server and six tools appear. Detailed operation guidance is in `docs/mcp-setup.md`.

## Files changed

- `pyproject.toml`, `uv.lock`
- `src/video_editor/mcp/__init__.py`, `src/video_editor/mcp/tools.py`, `src/video_editor/mcp/server.py`
- `src/video_editor/application/error_reporting.py`
- `src/video_editor/application/analyze_silence.py`, `src/video_editor/application/plan_edit.py`, `src/video_editor/application/remove_silence.py`
- `src/video_editor/application/doctor.py`
- `src/video_editor/cli/main.py`
- `src/video_editor/core/models/editing.py`
- `src/video_editor/editing/cut_planner.py`
- `src/video_editor/integrations/capcut/writer.py`, `src/video_editor/integrations/capcut/compatibility.py`
- `.codex/skills/capcut-silence-removal/SKILL.md`
- `README.md`, `docs/architecture.md`, `docs/compatibility.md`, `docs/mcp-setup.md`
- `docs/tasks/TASK-005-REPORT.md`, `docs/tasks/TASK-006-REPORT.md`

The existing silence-removal skill was subsequently updated after the user asked to prepare the workflow for edits. It now prefers the unified MCP edit tool for preview/application, uses `analyze_silence` only for analysis-only requests, and stops on unsupported features rather than trying a local CLI fallback or constructing cuts manually.

## Validation and evidence

- The dependency lock resolved the official `mcp` package to version 2.3.0; the project requirement is `mcp>=2.3.0,<3.0.0`.
- The launch environment and interpreter versions were inspected locally as stated above.
- The connected MCP log showed `inspect_project` failing with `AttributeError: 'CallToolResult' object has no attribute 'compatibility'`; its preceding validation errors confirmed the MCP wrapper had received the reader and selector as its own tool arguments. The code fix was made from this runtime evidence, but the already-running Codex MCP process has not reloaded the changed module.
- After the user restarted Codex Desktop, MCP `inspect_project` returned the selected project's metadata successfully. A read-only `remove_silence` dry run for `atualiza-estoque-ml` returned `PROJECT_INCOMPATIBLE` at `PROJECT_INSPECTION`, with `project_changed=false`. Inspection includes a general `keyframes: DETECTED` feature indicator, but the specific logged preflight failure was the duration mismatch described below; the feature indicator alone does not prove active keyframes.
- The error log and a read-only view of the existing project JSON showed the second segment has source duration `92,866,667` µs and timeline duration `92,866,666` µs at speed `1`, a one-microsecond discrepancy. The tolerance change is implemented but has not been exercised by a restarted MCP process.
- A subsequent read-only MCP analysis returned the last mapped interval ending at `100,666,667` µs while the original timeline ends at `100,666,666` µs; this reproduced the reported `INVALID_CUT_INTERVAL`. The mapper now clips that end to the segment boundary. The post-change dry run remains pending because the running MCP process must reload the source.
- Static review found that source-silence fragments touching at a CapCut segment boundary were padded separately. The planner now unions adjacent/overlapping timeline intervals before applying padding, so margins are preserved at the actual silence run's outer edges rather than duplicated at internal edit joins.
- Updated the skill to explain a `NO_CHANGES` result caused by padding/frame alignment and to ask before reducing margins or switching profiles. On the current project, the four mapped fragments total about 0.68 s; the `balanced` profile's 150 ms margins on each side may leave no complete 30 fps frame to cut, even after the interval-boundary fixes.
- No tests, quality tools, media generation, disposable project creation, GUI checks, or CapCut project writes were performed, per the current policy and request.
- `IMPLEMENTED` describes code and configuration scaffolding only. MCP launch, tool discovery, dry-run behavior, and user-selected project behavior require user validation.

## Limitations and next action

MCP read-only inspection and silence analysis are confirmed. The writer and planner accept only a one-microsecond 1x duration rounding difference; mapping is capped at segment and global timeline bounds; touching silence fragments are joined before padding. Restart the MCP server before retrying a dry run. If `balanced` yields no frame-aligned cuts, ask before previewing smaller margins. No edit has been applied, and CapCut write compatibility remains `NOT_VERIFIED` pending user validation.
