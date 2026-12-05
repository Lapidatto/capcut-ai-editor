---
name: capcut-silence-removal
description: Detect and remove silent intervals from an existing local CapCut Desktop project using the AI Video Editor engine. Use for silence removal, automatic silence cuts, long pauses, or limpeza de silêncios in a CapCut project.
---

# CapCut Silence Removal

## Objective

Remove silent intervals from an existing CapCut Desktop project while preserving speech, original media, and editable timeline segments. Use the existing AI Video Editor engine; do not implement new editing functionality during normal execution.

## Engine and runtime

Use the installed engine at:

`C:\Users\giull\OneDrive\Anexos de email\Documentos\automacao-pessoal\capcut-editor`

Do not clone, download, reinstall, update, or modify the engine during an editing operation. Execute locally on Windows in PowerShell, with the working directory set to the engine root. Reuse the installed Python environment, local configuration, FFmpeg, and FFprobe.

Resolve the existing local runtime using the documented installation. Prefer the existing CLI launcher:

- `uv run --locked --no-sync video-editor`
- If needed: `python -m uv run --locked --no-sync video-editor`
- If neither works, identify the already configured Python environment and installed CLI entry point.

Do not reinstall dependencies. If there is no valid runtime, report that instead of improvising.

## Operating constraints

- Keep processing local and use deterministic engine operations.
- Minimize LLM use.
- Do not inspect Python implementation files, run automated tests, Ruff, or Mypy.
- Do not create test media, duplicate projects or source media, use graphical interface automation, watch or reproduce videos, or render replacement videos.
- Do not upload local media or bypass operating system permissions.
- Never modify original video or audio files.
- Do not write CapCut project files directly or terminate CapCut.
- Use only the engine capabilities and commands described in its available CLI help and this skill. Do not invent commands.

The current writer is experimental until manual validation has been confirmed for the supported CapCut build and project shape. Keep integration compatibility unverified unless documented validation says otherwise.

## Supported workflow

Use the existing engine capabilities for project discovery, inspection, silence detection, cut planning, offline timeline editing, structural validation, and technical backup/recovery.

### Select and inspect a project

Use the project name, ID, or authorized path the user specifies. Never choose a project arbitrarily or create another project. If necessary, list candidates:

```powershell
video-editor projects --json
```

If names or IDs are ambiguous, use an exact authorized project path once the user identifies it. Keep the same selector throughout the operation.

When needed, inspect the selected project:

```powershell
video-editor inspect --project "<name>" --json
```

Use `--project-path` when needed to avoid ambiguity. Confirm project identity, readability, timeline structure, and referenced source media before proceeding.

### Check editing preconditions

The writer supports only the validated narrow project structure. Confirm that the project has a supported CapCut build and schema, one video track, one shared local video asset with embedded audio, known 1x playback speed, supported constant frame timing, and no unsupported temporal features.

CapCut must be closed before direct project-file writes. If it is open, ask the user to save and close it normally. Never close it automatically. If the engine blocks the operation, report its error; never bypass compatibility, timing, concurrency, or safety checks.

### Choose a silence profile

Use the explicitly requested profile; otherwise use balanced. Do not escalate to more aggressive settings after a failed edit.

| Profile | Threshold | Minimum silence | Padding before/after speech | Suggested use |
| --- | --- | --- | --- | --- |
| Conservative | -45 dBFS | 1.0 s | 0.2 s | Educational videos, interviews, detailed explanations, natural pacing |
| Balanced | -40 dBFS | 0.6 s | 0.15 s | Talking-head videos, tutorials, general content |
| Dynamic | -35 dBFS | 0.4 s | 0.1 s | Reels, Shorts, TikTok, fast-paced content |

Silence detection is based on audio amplitude, not speech understanding.

### Analyze silence

Run the analysis using the selected project and profile:

```powershell
video-editor analyze-silence --project "<name>" --profile balanced --json
```

Substitute the requested profile and parameters. Save successful JSON output in a unique operation directory inside the application workspace, for example `workspace/operations/<operation-id>/analysis.json`. Keep stdout JSON separate from stderr logs and use UTF-8. Never treat failed output as a successful analysis artifact.

If no timeline silences map to the analysis, return `NO_CHANGES` without applying edits.

### Plan cuts

Use the engine planner:

```powershell
video-editor plan-cuts --project "<name>" --analysis "<analysis-file>" --output "<plan-file>" --json
```

The engine handles speech padding, interval validation, frame alignment, source coordinates, Ripple Delete, excessive-removal blocking, and final duration. Do not calculate or edit cuts manually. If planning returns `NO_CHANGES`, report it and stop. If planning fails, report the error.

### Apply only when requested

For analysis-only requests, stop after analysis. For preview requests, return a concise cut-plan summary without applying it.

Apply only when the user explicitly requested editing and all runtime safety requirements are met:

```powershell
video-editor apply-cuts --project "<name>" --plan "<plan-file>" --json
```

Use the same project selector used for inspection, analysis, and planning. The existing writer handles backup, persistence, structural validation, and recovery. Do not alter CapCut JSON files, manually edit the generated plan, or create a duplicate project.

For initial experimental use, tell the user manual writer validation is pending unless documented otherwise. Edit only a project the user explicitly authorized.

### Evaluate the operation

Check both the process exit code and structured JSON result. Recognize `SUCCESS`, `NO_CHANGES`, `DRY_RUN`, `BLOCKED`, `FAILED`, `ROLLED_BACK`, and `RECOVERY_REQUIRED`. Process completion alone does not prove success.

If recovery is required, stop. Do not repeatedly retry failed writes, reapply a stale plan, or run a second silence-removal pass automatically.

## Error handling

When an operation fails:

1. Stop the workflow.
2. Report the error code and concise problem summary.
3. State whether available evidence indicates the project changed.
4. Report the recovery state and operation ID.
5. Explain the next user action.

Do not change source code, disable safeguards, or work around operational errors. Keep technical details in local logs. If project or media changes make a new analysis necessary, discard the old plan and perform a fresh analysis only when authorized.

## Manual validation

The user performs manual validation. After a successful edit, ask them to open the same project in CapCut and verify the expected duration, editable segments, applied cuts, preserved speech, and perceptual audio/video synchronization. For initial writer validation, also ask them to save, close, and reopen the project to verify persistence.

Do not perform these actions yourself or claim editorial quality or playback validation before the user confirms the result.

## Scope

This skill removes amplitude-based silent intervals only. It does not remove spoken mistakes, repeated words, unwanted sentences, or filler words. Those require separate capabilities or skills; do not implement them during silence-removal work.

## Final response

Respond compactly in the user's language. Include project name, operation status, profile, number of cuts applied, original and final duration, total duration removed, structural validation status, relevant warnings, and required manual validation. Do not return full timeline JSON, FFmpeg output, or development documentation.

Example:

> Editing completed.
>
> Project: Reels 01  
> Profile: balanced  
> Cuts applied: 12  
> Original duration: 02:34  
> Final duration: 02:08  
> Removed: 26 seconds  
> Structural validation: PASSED
>
> Open the same project in CapCut to verify the editing result.

