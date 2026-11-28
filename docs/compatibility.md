# Compatibility

## Current status

| Integration | Status | Evidence |
| --- | --- | --- |
| Windows | Detected | Windows 11, version 10.0.26200, x64 |
| Python target | Available | Project CLI and tests run with managed Python 3.12.16; system Python is 3.10.2 |
| FFmpeg / FFprobe | Available | Gyan Essentials 9.1 binaries execute successfully from ignored workspace tools; not added to global PATH |
| CapCut Desktop | Installed; open on the POC copy | App UI loaded and reopened the test duplicate |
| CapCut Desktop version | User-reported `9.9.0`; installed folder `9.9.0.4252` | User report plus application path; About dialog not independently checked |
| CapCut local offline cut POC | `OFFLINE_ONLY` for the narrow fixture | One simple 30 fps, 1x clip split on a closed duplicate; reopened, selected, played across join, saved, and reopened |
| Product CapCut project adapter | `NOT_VERIFIED` | No reusable project reader/writer is implemented in this package; broader schema behavior is untested |
| Live editing | `NOT_VERIFIED` | No validated live integration |

## Safety Modes

- `NOT_VERIFIED`: no production write operations are permitted.
- `LIVE_SUPPORTED`: allowed only after concurrency, autosave, persistence, save, and reopen behavior are proven.
- `OFFLINE_ONLY`: future writes require CapCut to be closed, with independent safeguards.
- `UNSUPPORTED`: no safe integration route is available.

Absence of a Windows file lock does not establish permission to edit. The current diagnostic command is read-only and never stops CapCut. Doctor readiness remains: development and media-analysis prerequisites are ready; product project inspection/editing are not ready because no reader/writer or validated adapter exists. The POC does not change the doctor's `NOT_VERIFIED` product-adapter status.
