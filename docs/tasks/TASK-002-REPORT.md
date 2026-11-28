# TASK-002 — CapCut Project Integration Report

Date: 2026-11-29  
Status: **Implemented — read-only scope complete**  
Branch at start: `task1-project-start`  
CapCut live editing and production project writing: **NOT_VERIFIED / NOT_IMPLEMENTED**

## 1. Summary

Implemented shared editor-neutral project, timeline, media, capability, and reader contracts plus a read-only CapCut Desktop adapter for the single locally observed draft schema. Added bounded project discovery, exact selection, schema/mirror validation, timeline normalization, feature blockers, deterministic project fingerprints, application use cases, and `projects`, `inspect`, `snapshot`, and `capabilities` CLI commands.

No production project-writing operation, automatic cut, silence detector, MCP server, or editing skill was introduced. TASK-003 was not started.

## 2. Initial baseline

The starting worktree was clean on `task1-project-start`; there were no TASK-002 changes to preserve. The repository had bootstrap diagnostics and the earlier experimental offline CapCut POC, but no reusable CapCut project reader. The existing local CapCut version setting was user-supplied; it is not treated as proof of adapter compatibility.

## 3. Residual audit fixes

- Removed test reliance on CapCut `9.9.0`, machine `local.toml`, user directories, installed CapCut processes, and ambient FFmpeg/FFprobe configuration. Tests now clear those environment overrides and use temporary paths/mocks.
- Replaced a fixed pytest base/cache directory with a cache-provider-free setup that works in the managed restricted environment.
- Added a shared machine-local config path helper and reused it in the doctor.
- Clarified direct-write safety rules and reconciled README, environment, compatibility, and POC documentation with the current state.
- Restored and validated the disposable CapCut duplicate as detailed in section 20.
- Reproduced the locked Python environment with a workspace-local managed Python 3.12.16 environment. `uv.lock` was not changed.

## 4. Architecture changes

Business use cases remain separate from the CLI. Generic domain contracts live under `core`; CapCut parsing and filesystem behavior stay in `integrations/capcut`; `application` exposes list and inspection use cases. The CapCut adapter implements the generic `ProjectReader` interface. No LLM, CLI, or future editing skill is required for these operations.

## 5. Files created

- `docs/contracts/project-snapshot.md`
- `docs/research/capcut-project-schema.md`
- `docs/tasks/TASK-002-CAPCUT-PROJECT-INTEGRATION.md` (the supplied task specification preserved in the repository)
- `docs/tasks/TASK-002-REPORT.md`
- `src/video_editor/application/inspect_project.py`
- `src/video_editor/application/list_projects.py`
- `src/video_editor/core/contracts.py`
- `src/video_editor/core/models/{__init__,capabilities,media,project,timeline}.py`
- `src/video_editor/integrations/{__init__,base}.py`
- `src/video_editor/integrations/capcut/{__init__,compatibility,discovery,fingerprint,inspector,normalizer,reader,schema}.py`
- `tests/__init__.py`
- `tests/fixtures/capcut/sanitized/README.md` and the minimal `valid_single_clip` synthetic fixture files
- `tests/helpers/capcut.py`
- `tests/unit/test_capcut_normalizer.py`
- `tests/unit/test_capcut_reader.py`
- `tests/unit/test_project_models.py`

## 6. Files modified

- `AGENTS.md`, `README.md`, `docs/architecture.md`, `docs/compatibility.md`, `docs/development.md`
- `docs/research/capcut-integration-spike.md`, `docs/research/environment-inspection.md`
- `pyproject.toml`
- `src/video_editor/application/doctor.py`
- `src/video_editor/cli/main.py`
- `src/video_editor/core/__init__.py`, `src/video_editor/core/config.py`, `src/video_editor/core/errors.py`
- `tests/conftest.py`, `tests/unit/test_cli.py`, `tests/unit/test_config.py`, `tests/unit/test_doctor.py`

The historical TASK-001.1 report was not rewritten. Local project/media content and user source files were not added to Git.

## 7. Generic contracts

`ProjectReference` and `ProjectSelector` represent discovered projects and require exactly one exact name, ID, or authorized path. `TimelineSnapshot`, `TimelineTrack`, and `TimelineSegment` preserve IDs, track types, separate source/timeline intervals, and integer microsecond coordinates. `MediaAsset` distinguishes editor-reported metadata from filesystem presence. `ProjectSnapshot`, `ProjectCompatibility`, and `CapabilityReport` capture fingerprints, detected features, warnings, blockers, and explicit capability states. See [the snapshot contract](../contracts/project-snapshot.md).

## 8. CapCut schema findings

The adapter uses the versioned identifier `capcut-desktop-draft-v1`. The observed files are `draft_meta_info.json`, root `draft_content.json`, and one `Timelines/<root-timeline-id>/draft_content.json` mirror. The project metadata ID is not assumed to equal the timeline ID. Timeline interval fields are integer microseconds; segment material references resolve against media material IDs. The adapter does not infer undocumented fields or claim other schema versions are supported. See [schema observations](../research/capcut-project-schema.md).

## 9. Discovery implementation

Discovery enumerates only immediate, non-symlink child directories of a configured project root (or the Windows default candidate), and reads only metadata needed to report IDs/names/status. It sorts results deterministically. Selection is exact and case-insensitive; duplicate names return an ambiguity error. Explicit project paths must resolve to immediate children of the configured root. Discovery does not scan media trees or enumerate arbitrary user folders.

## 10. Project reader implementation

The CapCut reader reads the required metadata and root/nested timeline JSON only. It limits JSON file sizes, rejects symlink project files/directories, validates stable file reads, requires exactly one supported nested mirror, checks project identity and mirror agreement, and uses typed application errors. It never writes project files and never reads source media bytes.

## 11. Timeline normalization

The normalizer converts source and target intervals to generic microsecond fields and preserves track/segment identifiers, material references, playback speed, frame rate, resolution, and reported duration. It reports gaps, overlaps, duplicate identifiers, unavailable assets, unsupported track/material features, and segments beyond the reported duration. Unknown features remain explicit; they block the preliminary simple-silence profile instead of being silently ignored. The profile is descriptive only and does not perform silence analysis or editing.

## 12. Compatibility handling

Compatibility reporting separates supported read operations from unimplemented work. Read capabilities are exposed for this schema handler; project writing and interval removal are `NOT_IMPLEMENTED`; live editing is `NOT_VERIFIED`. A version from user config is labeled user configuration and does not automatically validate an adapter. The one-off POC remains `OFFLINE_ONLY` evidence for its narrow experimental procedure.

## 13. Fingerprinting

Fingerprints are SHA-256 over sorted relevant relative paths and canonicalized JSON values. Known volatile timestamp keys are excluded; source media is excluded. The reader compares fingerprints before and after inspection and refuses to return a snapshot if relevant files change during the operation. Identical input produces a stable fingerprint; changing timeline content changes it.

## 14. CLI capabilities

- `video-editor projects [--json] [--capcut-projects-dir PATH]`
- `video-editor inspect (--project NAME | --project-id ID | --project-path PATH) [--json]`
- `video-editor snapshot (...) [--json]`
- `video-editor capabilities [optional selector] [--json]`

JSON modes emit structured output; expected integration errors become controlled CLI errors. Existing `version` and `doctor` commands remain available. Commands use the same application use cases as non-CLI callers.

## 15. Security verification

Automated checks cover exact selection and ambiguity, paths outside the authorized root, metadata parse failures, JSON size limits, supported schema shape, nested mirror and media-reference disagreement, missing files, before/after fingerprint invalidation, and project tree hash preservation. Symlink and per-file concurrent-read guards are implemented; platform-dependent symlink and file-timing branches are not all exercised by this suite. The CLI smoke test compares the complete disposable fixture inventory and SHA-256 values before and after projects/inspect/snapshot/capabilities reads. No CapCut process was terminated. The reader does not access media bytes.

## 16. Commands executed

Managed Python invocation was `python -m uv` because `uv.exe` is not on this shell's `PATH`. A fresh workspace-local Python 3.12.16 environment and cache were used; no machine-wide `PATH` change was made.

Successful commands:

```text
python -m uv sync --locked
python -m uv run --locked --no-sync ruff check .
python -m uv run --locked --no-sync ruff format --check .
python -m uv run --locked --no-sync mypy src
python -m uv run --locked --no-sync pytest -q
```

`uv sync --locked` resolved 28 locked packages and built/installed the local project. An initial sandboxed attempt could not resolve PyPI DNS while building `hatchling`; retry with network access succeeded. `uv.lock` remained unchanged. The reason for `--no-sync` on follow-up `uv run` validations is that the successful sync had already created the environment and installed the project; this avoids a redundant build-index fetch during those checks.

CLI smoke commands against a sanitized disposable fixture under the workspace passed:

```text
video-editor version                                  -> 0.1.0
video-editor doctor --json                            -> WARNING (diagnostics completed)
video-editor projects --capcut-projects-dir ... --json -> 1 project
video-editor inspect --project "Synthetic Single Clip" ... --json -> SUPPORTED, 3,000,000 µs
video-editor snapshot --project-id synthetic-project-001 ... --json -> 1 segment
video-editor capabilities --json                     -> 9 capabilities
```

The complete synthetic project fixture had identical file count and hashes before and after the CLI read. Its media placeholder was not decoded or modified.

## 17. Test results

`pytest -q`: **124 passed**. Coverage was emitted by the project's pytest configuration. New tests cover domain models, normalized timelines/features, discovery/selection, fingerprints, supported and unsupported schema, mirrors, read-only behavior, and CLI/doctor portability. Test fixture files are synthetic and sanitized; they do not claim independent runtime compatibility.

## 18. Coverage

Overall branch coverage: **87%** (target: at least 85%). Critical normalization and fingerprint paths: **94%** each; schema detection tests include valid and invalid shapes. The larger reader includes guarded OS/concurrency error branches not all triggered in the unit suite (reader file coverage: 76%). No coverage exclusion was added to raise the percentage.

## 19. Static analysis

- Ruff check: passed.
- Ruff format check: passed (62 files already formatted).
- Mypy: passed, no issues in 28 source files.

## 20. Restore validation

On the authorized disposable copy, 37 baseline files totaling 343,118 bytes were recorded and matched by SHA-256 before the app-open check. The copy opened in CapCut at its original `00:01:38:23` duration with one segment and played. CapCut changed four metadata/support files while opening; that state was preserved as ignored evidence. CapCut was closed normally, then all 37 files were restored and matched the original baseline hashes. The original project's 37 file hashes and source-media SHA-256 matched their baselines. No source project/media changed and no process was force-terminated.

The real CapCut open/play/restore evidence is distinct from the software adapter tests. The final CLI read-only smoke test used a sanitized disposable fixture, not a production or unrelated personal project.

## 21. Environment reproducibility

The machine provides `uv 0.13.10` as a Python module; the shell could not find a standalone `uv` executable. Locked sync succeeded with a managed Python 3.12.16 environment after network authorization. The lockfile was not modified. See [official uv Windows installation instructions](https://docs.astral.sh/uv/getting-started/installation/) and [uv project sync behavior](https://docs.astral.sh/uv/concepts/projects/sync/).

## 22. Known limitations

- Only the observed single-mirror schema is supported; projects with other layouts or malformed/inconsistent JSON are rejected.
- CapCut's runtime version was not independently read from its About screen; `9.9.0` remains user-reported and `9.9.0.4252` is the observed application folder version.
- No production writes, cuts, silence detection, audio synchronization measurement, rendered export, effects/transitions/captions workflow, live editing, MCP server, or skills are implemented.
- Source media is not decoded, probed, or hashed by the project reader.
- The original `PROJECT_SPECIFICATION.md` was not supplied and was not reconstructed.

## 23. Blockers

No blocker remains for the requested TASK-002 read-only scope. The product has no write capability by design. Additional schema versions, a live editing mechanism, and any later editing workflow require separate authorization and evidence.

## 24. Recommended next task

Review this report and the read-only adapter. When requested, define the next task around additional disposable schema fixtures and/or a separately bounded capability; do not infer permission to implement writes from the offline POC. TASK-003 has not been started.

## 25. Final status

TASK-002 and Stage 0 are complete for the authorized read-only scope. Validation is green at 122 tests, 87% branch coverage, Ruff, formatting, and mypy. Real CapCut restoration evidence passed on the disposable copy. Production write and live compatibility remain explicitly unavailable/unverified.
