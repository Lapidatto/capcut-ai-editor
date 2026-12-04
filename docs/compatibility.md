# Compatibility

## Current status

| Integration | Status | Evidence |
| --- | --- | --- |
| Windows | Detected | Windows 11, version 10.0.26200, x64 |
| Python target | Available | Project CLI and tests run with managed Python 3.12.16; system Python is 3.10.2 |
| FFmpeg / FFprobe | Available | Gyan Essentials 9.1 binaries execute successfully from ignored workspace tools; not added to global PATH |
| CapCut Desktop | Installed; closed after disposable restore validation | Restored test duplicate opened and played in the app |
| CapCut Desktop version | User-reported `9.9.0`; installed folder `9.9.0.4252` | User report plus application path; About dialog not independently checked |
| CapCut local offline cut POC | `OFFLINE_ONLY` for the narrow fixture | One simple 30 fps, 1x clip split on a closed duplicate; reopened, selected, played across join, saved, and reopened |
| Restore from pre-cut backup | Validated on disposable duplicate | 37/37 baseline SHA-256 values matched; original duration and one segment opened and played; CapCut changed four metadata files on open, then the duplicate was restored to baseline after closing |
| Product CapCut project reader | Supported for observed schema `capcut-desktop-draft-v1` | Read-only CLI successfully inspected the restored single-segment and preserved two-segment disposable POC projects; all 37 project file hashes per copy matched before and after reading; broader schema coverage is untested |
| FFprobe media inspection | `AVAILABLE` in code; local runtime validated | Metadata and audio stream inspection exercised against generated synthetic WAV and configured FFprobe |
| FFmpeg silence detection | `AVAILABLE` in code; local runtime validated | Balanced profile detected the expected synthetic intervals; source audio timestamps are normalized against the probed origin |
| CapCut silence-to-timeline mapping | `AVAILABLE` for a restricted project shape | Both disposable project copies analyzed read-only; mapped intervals were returned and 37-file tree hashes were unchanged |
| Product CapCut project writer | `NOT_VERIFIED` pending editor validation | New writer applied explicit single and multiple cuts plus silence-derived cuts with padding to disposable copies; the reader verified segment ranges, durations, mirrored files, and schema. Controlled partial-write recovery restored the original fingerprint. Manual CapCut open, playback, audio sync, save, and reopen checks are pending. |
| Live editing | `NOT_VERIFIED` | No validated live integration |

## Safety Modes

- `NOT_VERIFIED`: no production write operations are permitted.
- `LIVE_SUPPORTED`: allowed only after concurrency, autosave, persistence, save, and reopen behavior are proven.
- `OFFLINE_ONLY`: future writes require CapCut to be closed, with independent safeguards.
- `UNSUPPORTED`: no safe integration route is available.

Absence of a Windows file lock does not establish permission to edit. Writes are permitted only with CapCut detected closed, process state known, the observed project schema, and the supported build. The writer currently requires one video track, one shared local video with embedded audio, 1x segments, no active keyframes, effects, transitions, captions, extra tracks, or missing media. It changes the root and nested `draft_content.json` mirrors plus `draft_meta_info.json.tm_duration`. A verified backup of those files and a transaction journal are stored under the configured workspace; original media is excluded. If any project file has an unexpected hash after a partial write, automatic recovery stops and preserves the backup. The `plan-cuts` command accepts repeatable `--remove start:end` intervals in original timeline seconds or an existing TASK-003 `--analysis` JSON with optional padding. `apply-cuts --dry-run` validates without modifying the project. Writing capability stays `NOT_VERIFIED` until the new production adapter passes the pending CapCut manual checks; the narrow previous POC is separate evidence. Silencedetect is an amplitude heuristic, so silence-derived cuts need editorial review. No render/export is produced. The original `PROJECT_SPECIFICATION.md` was not supplied and was not reconstructed.

Edit errors are returned as compact JSON when `--json` is used. Relevant codes include `INVALID_CUT_INTERVAL`, `INVALID_CUT_PLAN`, `PROJECT_INCOMPATIBLE`, `PROJECT_STATE_CHANGED`, `MEDIA_STATE_CHANGED`, `CAPCUT_PROJECT_OPEN`, `CAPCUT_STATE_UNKNOWN`, `REMOVAL_LIMIT_EXCEEDED`, `EMPTY_TIMELINE_NOT_ALLOWED`, `BACKUP_FAILED`, `PROJECT_WRITE_FAILED`, `PROJECT_VALIDATION_FAILED`, and `RECOVERY_REQUIRED`. `operation_id`, `project_changed`, `recovered`, and `recovery_available` distinguish the outcome and backup state.
