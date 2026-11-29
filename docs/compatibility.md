# Compatibility

## Current status

| Integration | Status | Evidence |
| --- | --- | --- |
| Windows | Detected | Windows 11, version 10.0.26200, x64 |
| Python target | Partially available | Host has Python 3.10.2; project requires Python 3.12 |
| FFmpeg / FFprobe | Not found | Neither command is on PATH |
| CapCut Desktop | Installed; running | Executable detected; CapCut processes present |
| CapCut project inspection/writing | `NOT_VERIFIED` | No schema validation or safe write test performed |
| Live editing | `NOT_VERIFIED` | No validated live integration |

## Safety Modes

- `NOT_VERIFIED`: no production write operations are permitted.
- `LIVE_SUPPORTED`: allowed only after concurrency, autosave, persistence, save, and reopen behavior are proven.
- `OFFLINE_ONLY`: future writes require CapCut to be closed, with independent safeguards.
- `UNSUPPORTED`: no safe integration route is available.

Absence of a Windows file lock does not establish permission to edit. The current diagnostic command is read-only and never stops CapCut.
