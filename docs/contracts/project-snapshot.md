# Project snapshot contract

The shared `ProjectReader` contract keeps project discovery and inspection independent of CapCut storage and CLI presentation. Implementations return validated Pydantic domain models; application use cases do not import CLI code.

## Main objects

- `ProjectReference` identifies an editor project by ID, name, and absolute path, with discovery status and optional timestamps.
- `ProjectSelector` requires exactly one exact name, ID, or authorized path.
- `TimelineSnapshot` and `TimelineTrack` preserve track ordering, IDs, track types, segment counts, and reported project duration.
- `TimelineSegment` stores source and timeline start/duration as nonnegative integer microseconds. Source trim and destination placement remain distinct. Playback speed is a decimal string when known.
- `MediaAsset` records editor-reported metadata and whether a path exists; media bytes are not read or hashed.
- `ProjectSnapshot` groups the project reference, stable project fingerprint, normalized timeline, media references, detected feature statuses, compatibility, and available capabilities.
- `CapabilityReport` distinguishes `AVAILABLE`, `BLOCKED`, `NOT_IMPLEMENTED`, and `NOT_VERIFIED` operations with reasons and constraints.

## Read behavior

The CapCut implementation reads only project metadata, root timeline JSON, and the single nested timeline mirror supported by its versioned schema handler. It verifies stable reads, mirrored structure, and a before/after fingerprint. Unsupported structures fail with typed errors instead of returning a verified-looking partial snapshot. Fingerprints cover sorted relevant project JSON, canonicalized without volatile timestamps; referenced media is excluded.

The models are editor-independent. Another adapter can implement the same reader contract and produce these shared models without reproducing CapCut parsing. No project-writing contract is exposed in TASK-002.
