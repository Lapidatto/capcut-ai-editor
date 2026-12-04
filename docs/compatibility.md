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
| Product CapCut project writing | `NOT_IMPLEMENTED` | TASK-002 introduces no project mutation |
| Live editing | `NOT_VERIFIED` | No validated live integration |

## Safety Modes

- `NOT_VERIFIED`: no production write operations are permitted.
- `LIVE_SUPPORTED`: allowed only after concurrency, autosave, persistence, save, and reopen behavior are proven.
- `OFFLINE_ONLY`: future writes require CapCut to be closed, with independent safeguards.
- `UNSUPPORTED`: no safe integration route is available.

Absence of a Windows file lock does not establish permission to edit. The reader is read-only and refuses unsupported or inconsistent project structures. Audio synchronization has not been objectively measured; no rendered export was checked. The original `PROJECT_SPECIFICATION.md` was not supplied and was not reconstructed.
