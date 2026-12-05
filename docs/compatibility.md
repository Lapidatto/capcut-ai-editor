# Compatibility

## Current status

| Integration | Status | Evidence |
| --- | --- | --- |
| Windows | Detected | Windows 11, version 10.0.26200, x64 |
| Python target | Available | Project CLI and tests run with managed Python 3.12.16; system Python is 3.10.2 |
| FFmpeg / FFprobe | Available | Gyan Essentials 9.1 binaries execute successfully from ignored workspace tools; not added to global PATH |
| CapCut Desktop | Installed; closed after disposable restore validation | Restored test duplicate opened and played in the app |
| CapCut Desktop version | User-reported `9.9.0`; installed folder `9.9.0.4252` | User report plus application path; About dialog not independently checked |
| CapCut project discovery paths | Modern `User Data\Projects\com.lveditor.draft` and legacy `CapCut Drafts` | Local inspection found the modern root empty and projects under `%LOCALAPPDATA%\CapCut\CapCut Drafts`; discovery now prefers a known layout containing immediate draft metadata/timeline files. Explicit `--capcut-projects-dir` still takes precedence. |
| CapCut local offline cut POC | `OFFLINE_ONLY` for the narrow fixture | One simple 30 fps, 1x clip split on a closed duplicate; reopened, selected, played across join, saved, and reopened |
| Restore from pre-cut backup | Validated on disposable duplicate | 37/37 baseline SHA-256 values matched; original duration and one segment opened and played; CapCut changed four metadata files on open, then the duplicate was restored to baseline after closing |
| Product CapCut project reader | Supported for observed schema `capcut-desktop-draft-v1` | Read-only CLI successfully inspected the restored single-segment and preserved two-segment disposable POC projects; all 37 project file hashes per copy matched before and after reading; broader schema coverage is untested |
| FFprobe media inspection | `AVAILABLE` in code; local runtime validated | Metadata and audio stream inspection exercised against generated synthetic WAV and configured FFprobe |
| FFmpeg silence detection | `AVAILABLE` in code; local runtime validated | Balanced profile detected the expected synthetic intervals; source audio timestamps are normalized against the probed origin |
| CapCut silence-to-timeline mapping | `AVAILABLE` for a restricted project shape | Both disposable project copies analyzed read-only; mapped intervals were returned and 37-file tree hashes were unchanged |
| Unified `remove-silence` operation | `VALIDATED_BY_USER`; compatibility scope unspecified | User confirmed manual TASK-005 validation in the TASK-006 request. The tested CapCut build, project schema, and project details were not supplied, so this does not promote general writer compatibility. |
| MCP Python SDK / STDIO | Implemented; pending user validation | Uses the official Python SDK locked to 2.3.0 and calls the existing application use cases directly. Local Codex Desktop launch/configuration has not yet been confirmed by the user. |
| Product CapCut project writer | `NOT_VERIFIED` pending manual editor checks | TASK-004.1 writer applied a 5–8 s cut to the app-recognized disposable `AI_EDITOR_TEST_TASK004_VALIDATION` (98.766666 → 95.766666 s; 2 segments) and four silence-derived intervals to `AI_EDITOR_TEST_TASK004_SILENCE_VALIDATION` (98.766666 → 93.200003 s; 4 segments). The first copy opened in CapCut 9.9.0.4252 and showed 01:35:23 at 30 fps with the playhead at the 5 s join. Manual playback, audio/video continuity, save, close, and reopen persistence remain pending. |
| Live editing | `NOT_VERIFIED` | No validated live integration |

## Safety Modes

- `NOT_VERIFIED`: no production write operations are permitted.
- `LIVE_SUPPORTED`: allowed only after concurrency, autosave, persistence, save, and reopen behavior are proven.
- `OFFLINE_ONLY`: future writes require CapCut to be closed, with independent safeguards.
- `UNSUPPORTED`: no safe integration route is available.

Writes are permitted only with CapCut detected closed, process state known, the observed project schema, and the supported build. The writer currently requires one video track, one shared local video with embedded audio, 1x segments, verified constant presentation-timestamp steps, no active keyframes, effects, transitions, captions, extra tracks, or missing media. Plans pin the exact project path as well as the project ID because CapCut's duplicate action can retain an ID across drafts. A process-owned Windows byte-range lock serializes operations per project ID and is released by Windows after a process exits. The writer changes the root and nested `draft_content.json` mirrors plus `draft_meta_info.json.tm_duration`. A verified backup of those files and a transaction journal are stored under the configured workspace; original media is excluded. Dry-run detects interrupted journals without restoring or changing them. If any project file has an unexpected hash after a partial write, automatic recovery stops and preserves the backup. The `plan-cuts` command accepts repeatable `--remove start:end` intervals in original timeline seconds or an existing TASK-003 `--analysis` JSON with optional padding. Writing capability stays `NOT_VERIFIED` until manual CapCut playback, audio/video continuity, save, close, and reopen checks pass; the narrow previous POC is separate evidence. Silencedetect is an amplitude heuristic, so silence-derived cuts need editorial review. No render/export is produced. The original `PROJECT_SPECIFICATION.md` was not supplied and was not reconstructed.

Edit errors are returned as compact JSON when `--json` is used. Relevant codes include `INVALID_CUT_INTERVAL`, `INVALID_CUT_PLAN`, `PROJECT_INCOMPATIBLE`, `PROJECT_STATE_CHANGED`, `MEDIA_STATE_CHANGED`, `PROJECT_EDIT_IN_PROGRESS`, `CAPCUT_PROJECT_OPEN`, `CAPCUT_STATE_UNKNOWN`, `REMOVAL_LIMIT_EXCEEDED`, `EMPTY_TIMELINE_NOT_ALLOWED`, `BACKUP_FAILED`, `PROJECT_WRITE_FAILED`, `PROJECT_VALIDATION_FAILED`, and `RECOVERY_REQUIRED`. `operation_id`, `project_changed`, `recovered`, and `recovery_available` distinguish the outcome and backup state.
