
# TASK-002 — CapCut Project Integration

## 1. Identification

- Project: AI Video Editor
- Task ID: TASK-002
- Type: Feature / Integration Foundation
- Priority: P0
- Previous tasks: TASK-001 and TASK-001.1
- Platform: Windows
- Editor: CapCut Desktop
- Reference repository:
  https://github.com/Lapidatto/capcut-ai-editor
- Reference branch: main
- Audited baseline: 85bf08e748757067f5d0574fe206c9bfed67ce1d

---

## 2. Context

The AI Video Editor is a generic, extensible,
local video editing automation engine.

It is not a dedicated silence-removal application.

Silence removal will be its first complete
editing workflow.

Future AI skills will consume reusable technical
capabilities provided by this single software
project.

The engine will be responsible for deterministic
operations, project handling, validation,
integrations and safety.

Skills will guide agents in selecting and
combining these capabilities.

TASK-001 established the project foundation.

TASK-001.1 improved diagnostics, configuration,
logging, tests and environment readiness.

A narrow offline CapCut proof of concept
was successfully executed.

The proof of concept demonstrated that a
disposable CapCut-native duplicate could
be modified programmatically while the
editor was closed.

The modified project was successfully opened,
played, saved, closed and reopened.

However, the experimental script is not
a reusable production integration.

TASK-002 shall transform the knowledge acquired
during the experiment into a reusable,
read-only project integration layer.

---

## 3. Mandatory reference documents

Before implementing, read:

- AGENTS.md
- README.md
- pyproject.toml
- docs/architecture.md
- docs/development.md
- docs/compatibility.md
- docs/tasks/TASK-001-PROJECT-BOOTSTRAP.md
- docs/tasks/TASK-001-REPORT.md
- docs/tasks/TASK-001.1-SPECIFICATION.md
- docs/tasks/TASK-001.1-REPORT.md
- docs/research/capcut-integration-spike.md
- docs/research/environment-inspection.md
- docs/adr/

Read PROJECT_SPECIFICATION.md if supplied.

Do not recreate an absent original
specification by inventing requirements.

Inspect the local proof-of-concept artifacts:

    workspace/experiments/capcut-poc/

These artifacts are intentionally excluded
from Git.

Review, when locally available:

- Experimental Python script.
- Original project manifests.
- Native duplicate manifests.
- Pre-cut backup.
- Post-cut project state.
- Manual validation evidence.
- File-level differences.
- Root timeline structure.
- Nested timeline structure.
- Duration metadata.

Do not treat the experimental implementation
as production-ready code.

Extract validated technical knowledge from it.

---

## 4. Main objective

Implement a reusable CapCut integration
capable of:

1. Locating existing CapCut projects.
2. Identifying projects by name, ID or path.
3. Reading supported project metadata.
4. Reading supported timeline structures.
5. Identifying tracks and segments.
6. Identifying media assets.
7. Mapping segment references to source media.
8. Identifying temporal units.
9. Normalizing CapCut-specific data.
10. Producing a generic ProjectSnapshot.
11. Detecting incompatible project structures.
12. Reporting available integration capabilities.
13. Exposing results through the CLI.
14. Producing machine-readable JSON.
15. Preserving all original project files.

All production functionality introduced
in this task must be read-only.

---

## 5. Scope

### 5.1. In scope

- Residual TASK-001.1 corrections.
- Generic project models.
- Generic timeline models.
- Generic media asset models.
- Generic editor integration contracts.
- CapCut project discovery.
- CapCut project selection.
- CapCut metadata reader.
- CapCut timeline reader.
- Schema detection.
- Version-specific format handling.
- Media reference resolution.
- Project fingerprinting.
- Compatibility inspection.
- Capability reporting.
- Read-only CLI commands.
- JSON output.
- Tests.
- Sanitized fixtures.
- Integration documentation.

### 5.2. Out of scope

Do not implement:

- Production project writing.
- Automatic silence removal.
- FFmpeg silence detection.
- Production audio analysis engine.
- Whisper.
- Silero VAD.
- Transcription.
- Segment mutation.
- Ripple Delete.
- CutPlanner.
- Production TimelineTransformer.
- Production BackupManager.
- Production TransactionManager.
- Live editing.
- MCP server.
- Skills.
- GUI.
- Video export.
- Cloud integrations.

A narrowly scoped restoration experiment
on the existing disposable POC project is
allowed only to close the prior validation
gap.

No production project modification is allowed.

---

## 6. Stage 0 — Close residual audit findings

Before implementing the new integration,
resolve the remaining issues from TASK-001.1.

### 6.1. FIX-001 — Environment-independent tests

The current test suite contains assertions
depending on the ignored machine-local
configuration file.

Examples include assumptions that:

- CapCut version is always 9.9.0.
- config/local.toml is always present.
- The configuration source is always custom+local.

These assumptions are not portable.

Review:

    tests/unit/test_config.py
    tests/unit/test_cli.py
    tests/conftest.py

Implement isolated fixtures using temporary
configuration files and controlled environment
variables.

The unit suite must run without:

- CapCut installed.
- FFmpeg installed.
- FFprobe installed.
- config/local.toml.
- workspace/tools.
- User-specific directories.
- Existing CapCut projects.
- User-specific environment variables.

Mock external dependencies where appropriate.

Separate unit tests from environment-specific
integration tests.

Validate the suite in an isolated configuration
that cannot read the real machine-local file.

Do not delete or overwrite the user's real
local configuration.

Acceptance criteria:

- [ ] Unit tests do not depend on CapCut 9.9.0.
- [ ] Unit tests do not depend on local.toml.
- [ ] Tests use deterministic fixtures.
- [ ] Tests pass without real CapCut projects.
- [ ] Tests do not invoke unmocked external tools
      unless explicitly classified as integration tests.

### 6.2. FIX-002 — Validate restoration

Use only the existing disposable POC project
or another explicitly authorized disposable
duplicate.

Verify that the pristine backup is available.

Before restoration:

- Ensure CapCut is closed.
- Verify backup identity.
- Verify backup checksums.
- Verify destination identity.
- Preserve the currently edited copy.

Restore the disposable project from its
pre-cut baseline.

Validate:

- Restored timeline duration.
- Restored segment count.
- Restored file checksums.
- Original media integrity.
- Opening in CapCut.
- Playback after restoration.

If UI validation requires user interaction,
provide exact instructions and record the
validation status separately.

Do not implement the production BackupManager
in this activity.

### 6.3. FIX-003 — Reproducible uv environment

Investigate why uv was unavailable in the
final shell session of TASK-001.1.

Validate:

    uv --version
    uv sync --locked

If uv is installed outside PATH, document
its actual invocation method.

Do not change global Windows PATH without
authorization.

Verify that a new contributor can reproduce
the Python environment using documented
installation instructions.

### 6.4. FIX-004 — Documentation consistency

Review AGENTS.md safety language.

Distinguish:

- Direct file modification while CapCut is open:
  prohibited.

- Future live integration through a verified
  mechanism:
  potentially supported, but not validated.

The documentation must not contradict itself.

Record the outstanding audio synchronization
validation requirement.

Record the missing original specification
if it has not been provided.

---

## 7. Architectural principles

### 7.1. One engine, multiple capabilities

The integration must be reusable by:

- Silence removal.
- Speech editing.
- Caption generation.
- Visual editing.
- Future timeline operations.
- Future export operations.

Do not design models exclusively around
silence detection.

### 7.2. Editor-independent domain models

Generic models must not depend on CapCut
field names.

CapCut-specific concepts must be translated
inside the integration layer.

For example:

Generic model:

    source_start_us

Possible CapCut representation:

    source_timerange.start

Do not leak editor-specific JSON structures
into generic business logic.

### 7.3. Read-only behavior

All project discovery, inspection, loading,
normalization and validation operations
must preserve the project files.

No method implemented in this task may
write to a real CapCut project.

### 7.4. Explicit compatibility

Never infer compatibility solely from:

- CapCut being installed.
- A project containing JSON.
- A recognized directory name.
- A user-reported version.
- Successful parsing of one file.

Separate project readability from
production editing compatibility.

### 7.5. Fail-safe behavior

Unknown or inconsistent structures must
produce controlled diagnostic results.

Do not silently discard unrecognized tracks,
effects or other project elements.

---

## 8. Proposed directory structure

Extend the existing src layout.

    src/video_editor/
      core/
        config.py
        errors.py
        contracts.py
        models/
          project.py
          media.py
          timeline.py
          capabilities.py

      application/
        doctor.py
        list_projects.py
        inspect_project.py

      integrations/
        __init__.py
        base.py

        capcut/
          __init__.py
          discovery.py
          reader.py
          inspector.py
          schema.py
          normalizer.py
          compatibility.py
          fingerprint.py

      cli/
        main.py

      services/
        logging.py

    tests/
      unit/
      integration/
      contract/
      fixtures/
        capcut/
          sanitized/

    docs/
      research/
      adr/
      tasks/

This structure is a reference.

Adjust when technically justified.

Avoid empty packages and speculative
abstractions.

Do not introduce a dynamic plugin framework.

---

## 9. Generic domain models

Use typed Pydantic models where validation
and serialization are required.

Use integer microseconds for normalized
time values.

Do not use floats as the internal timeline
coordinate representation.

### 9.1. ProjectReference

Minimum fields:

- editor
- project_id
- project_name
- project_path

Optional fields:

- created_at
- updated_at
- duration_us
- source_version
- discovery_status

A project path must be represented
consistently and validated.

Do not use the project name as the
only unique identifier.

### 9.2. MediaAsset

Minimum fields:

- asset_id
- media_type
- file_path
- exists
- duration_us, when available
- source_metadata

Media types should be extensible.

Initial examples:

- video
- audio
- image
- text
- unknown

Do not run FFprobe automatically as part
of every project read.

Media metadata found in CapCut must be
identified as editor-reported metadata.

Do not represent it as independently
verified file metadata.

Detailed media probing belongs to TASK-003.

### 9.3. TimelineSegment

Minimum fields:

- segment_id
- track_id
- asset_id
- source_start_us
- source_duration_us
- timeline_start_us
- timeline_duration_us
- playback_speed
- segment_type

Represent playback speed using an exact
or explicitly validated numeric representation
where practical.

Unsupported speed curves or temporal
transformations must be identified.

Do not silently assume 1x playback speed
when the source data does not establish it.

### 9.4. TimelineTrack

Minimum fields:

- track_id
- track_type
- segment_count
- segments

Identify unknown track types.

Do not discard tracks that are outside
the current editing scope.

### 9.5. TimelineSnapshot

Minimum fields:

- duration_us
- tracks
- segment_count
- frame_rate, when known
- resolution, when known
- warnings

Preserve the distinction between:

- Source duration.
- Source interval duration.
- Target interval duration.
- Complete timeline duration.

### 9.6. ProjectSnapshot

Minimum fields:

- schema_version
- editor
- editor_version
- editor_version_source
- project_reference
- project_fingerprint
- timeline
- media_assets
- detected_features
- compatibility
- available_capabilities
- warnings

The model must be serializable to JSON.

### 9.7. CapabilityStatus

Suggested states:

- AVAILABLE
- UNSUPPORTED
- NOT_VERIFIED
- NOT_IMPLEMENTED
- BLOCKED

Do not use a boolean alone when a capability
requires additional context.

Each capability result should contain:

- capability_name
- status
- reason
- constraints

### 9.8. ProjectCompatibility

Separate these concepts:

- metadata_read_status
- timeline_read_status
- schema_status
- offline_poc_status
- production_write_status
- live_write_status
- detected_features
- blocking_reasons
- warnings

The narrow proof of concept may remain
recorded as OFFLINE_ONLY.

Production writing must remain unavailable.

---

## 10. Editor integration contract

Define a generic interface for project
discovery and inspection.

Example:

    class ProjectReader(Protocol):

        def discover_projects(
            self
        ) -> list[ProjectReference]:
            ...

        def resolve_project(
            self,
            reference: ProjectSelector
        ) -> ProjectReference:
            ...

        def inspect_project(
            self,
            reference: ProjectReference
        ) -> ProjectInspection:
            ...

        def read_project(
            self,
            reference: ProjectReference
        ) -> ProjectSnapshot:
            ...

        def get_capabilities(
            self,
            reference: ProjectReference
        ) -> CapabilityReport:
            ...

The contract may be adapted as required.

The application layer must depend on
generic integration contracts rather than
directly accessing CapCut JSON.

Do not implement writer methods or
fake write capabilities in this task.

---

## 11. CapCut project discovery

Implement discovery using the effective
project directory configuration.

Respect the existing configuration precedence.

The default Windows path remains a candidate,
not a universal contract.

Use the configured directory when available.

Discovery should:

1. Validate the directory.
2. Enumerate candidate project directories.
3. Identify relevant metadata.
4. Extract project identifiers.
5. Extract project names.
6. Return structured results.
7. Report invalid or unreadable candidates.

Do not recursively scan arbitrary user
directories.

Handle:

- Empty projects directory.
- Missing projects directory.
- Permission errors.
- Invalid project directories.
- Duplicate names.
- Duplicate identifiers.
- Missing metadata files.
- Invalid metadata.
- Non-project directories.
- Unicode names.
- Paths containing spaces.
- Junctions and symbolic links.
- Cloud-only or unavailable files.

Do not hydrate cloud-only media automatically.

Do not modify directory contents.

A malformed project must not necessarily
prevent discovery of other valid projects.

---

## 12. Project selection

Support project selection by:

- Project name.
- Project ID.
- Explicit project path.

Selection rules:

### Project name

Use an exact or documented normalized
name comparison.

If more than one project matches,
return an ambiguity error.

Never choose arbitrarily.

### Project ID

Use the identifier established by
validated project metadata.

### Project path

Resolve and validate the requested path.

Require it to remain within an explicitly
authorized project root unless a separate
explicit path policy is documented.

Do not traverse arbitrary user folders.

### Invalid combinations

Reject conflicting selectors.

Examples:

    --project together with --project-id

unless the CLI explicitly supports and
validates their combination.

---

## 13. CapCut schema investigation

Review the local POC evidence before
implementing schema handling.

Document the exact files identified
during the successful experiment.

Determine:

- Root project metadata files.
- Root timeline files.
- Nested timeline files.
- Authoritative timeline selection.
- Mirrored timeline behavior.
- Duration metadata.
- Project identifiers.
- Timeline identifiers.
- Material identifiers.
- Segment identifiers.
- Media reference structure.
- Temporal units.

Do not assume that file names from
community tools are authoritative.

Document verified schema characteristics
for the tested CapCut build.

The report established a successful
offline POC associated with Desktop 9.9.0
and installed build folder 9.9.0.4252.

Distinguish the user-reported version from
independently obtained runtime information.

If local evidence is unavailable,
do not invent schema mappings.

Record the blocker and continue generic
model development where possible.

---

## 14. Version-specific schema handling

Implement a narrowly scoped handler
for the verified local draft structure.

Do not claim universal CapCut support.

Separate:

- Schema recognition.
- Schema parsing.
- Model normalization.
- Feature compatibility.

For unknown schemas:

- Discovery may return limited metadata.
- Inspection may report diagnostics.
- Full timeline normalization must be
  blocked when unsafe or unreliable.
- Production writing remains unavailable.

Use structural signatures where appropriate.

Do not assume a matching application
version guarantees a matching project schema.

A versioned schema handler may be introduced
without creating a complex registry framework.

---

## 15. Project reader

Implement a read-only reader capable
of loading supported project files.

Requirements:

- Handle file encoding correctly.
- Handle malformed JSON.
- Handle truncated files.
- Handle missing files.
- Handle unsupported formats.
- Handle file access errors.
- Validate expected structures.
- Preserve unknown-feature information.
- Detect inconsistent identifiers.
- Detect missing references.

Do not rewrite or reformat the source files.

Do not attempt to decrypt protected formats.

### 15.1. Mirrored timeline validation

The POC required synchronization of
multiple project files.

Implement detection of the relevant
mirrored structures.

Where applicable, compare:

- Timeline identifiers.
- Segment identifiers.
- Segment counts.
- Source intervals.
- Target intervals.
- Durations.
- Material references.

Do not require byte-identical files when
the actual format permits legitimate
differences.

Document which fields must agree.

If authoritative timeline selection is
ambiguous, block reliable normalization.

### 15.2. Concurrent modifications

CapCut may change project files during
inspection.

Detect relevant state changes across
the read operation using fingerprints,
file metadata or another validated mechanism.

If a consistent snapshot cannot be obtained:

- Report a concurrent state conflict.
- Retry only within documented limits.
- Never silently combine inconsistent states.

Reading while CapCut is open may be
supported only where a consistent snapshot
can be obtained.

This does not authorize writing.

---

## 16. Media asset resolution

Identify project material references.

Resolve media asset IDs to source paths.

Handle:

- Existing media.
- Missing media.
- Absolute paths.
- Relative paths.
- Windows path separators.
- Unicode filenames.
- Paths containing spaces.
- Duplicate references.
- Multiple segments referencing one asset.
- Unavailable cloud files.

Do not copy media.

Do not move media.

Do not generate proxy media.

Do not modify media.

Do not scan the entire disk to find
missing files.

Missing assets must be represented
in the inspection result.

A missing asset may block future editing
without preventing useful metadata inspection.

---

## 17. Timeline normalization

Translate supported CapCut structures
into generic timeline models.

Example:

CapCut-specific fields:

    source_timerange.start
    source_timerange.duration
    target_timerange.start
    target_timerange.duration
    material_id

Generic fields:

    source_start_us
    source_duration_us
    timeline_start_us
    timeline_duration_us
    asset_id

Use mappings confirmed by local evidence.

Do not invent mappings based solely on
field-name similarity.

Validate:

- Integer temporal values.
- Nonnegative starts.
- Positive segment durations.
- Reference integrity.
- Unique segment identifiers.
- Track membership.
- Known timeline boundaries.
- Temporal unit consistency.

Identify existing:

- Timeline gaps.
- Timeline overlaps.
- Trimmed clips.
- Multiple source intervals.
- Multiple media assets.
- Playback speed changes.

Do not modify these structures.

Existing gaps and overlaps may be
legitimate in general editing projects.

Report them rather than automatically
changing or rejecting them in the
generic model.

Apply feature-specific restrictions
during compatibility evaluation.

---

## 18. Feature detection

Identify project features where supported
by the observed schema.

Initial feature categories:

- Single video track.
- Multiple video tracks.
- Audio tracks.
- Embedded audio references.
- External audio references.
- Multiple segments.
- Multiple media assets.
- Trimmed source intervals.
- Playback speed changes.
- Captions.
- Text overlays.
- Effects.
- Transitions.
- Keyframes.
- Unknown structures.

Do not claim feature absence when it
cannot be reliably established.

Represent uncertain findings explicitly.

Example:

    {
      "feature": "transitions",
      "status": "NOT_VERIFIED"
    }

Do not implement the editing of these
features.

The goal is identification and
compatibility reporting.

---

## 19. Compatibility validation

Create reusable compatibility evaluation.

Do not conflate generic project validity
with eligibility for a specific operation.

Example:

A project with multiple tracks may be
structurally valid and readable.

However, it may be incompatible with
the first automatic silence-removal
workflow.

Represent both states independently.

### Initial silence-removal candidate profile

The planned first workflow requires:

- One primary video track.
- One source video asset.
- One or more supported simple segments.
- Embedded audio.
- Normal playback speed.
- No unsupported effects.
- No unsupported transitions.
- No captions or text overlays.
- Valid source references.
- Consistent temporal coordinates.
- Known project schema.

Do not declare the project editable
merely because these conditions are met.

Report eligibility as preliminary.

Additional media, safety and write
validations will be implemented later.

---

## 20. Project fingerprinting

Implement a read-only project fingerprint.

The fingerprint should represent the
relevant project state.

Use SHA-256 where appropriate.

Include:

- Relevant project files.
- Deterministic file ordering.
- Relative file identities.
- Relevant file contents.
- Schema identifier.

Avoid hashing entire large source videos
during normal project discovery.

Media integrity validation can be
performed separately when required.

Define the difference between:

- Project fingerprint.
- Media identity.
- Media content checksum.

Do not include volatile timestamps
unless technically necessary.

Ensure repeated reads of an unchanged
project produce equivalent fingerprints.

Detect changes to relevant timeline files.

---

## 21. CLI commands

Extend the existing Typer CLI.

Preserve existing:

    video-editor version
    video-editor doctor
    video-editor doctor --json

Add the following functional commands.

### 21.1. List projects

    video-editor projects

JSON mode:

    video-editor projects --json

Display:

- Project name.
- Project ID.
- Project duration, when available.
- Project path.
- Discovery status.
- Basic readability status.

Do not perform full media analysis for
every discovered project.

### 21.2. Inspect project

    video-editor inspect --project "AI_EDITOR_TEST_001"

Alternative selectors:

    video-editor inspect --project-id "<id>"

    video-editor inspect --project-path "<path>"

JSON mode:

    video-editor inspect --project "AI_EDITOR_TEST_001" --json

Display:

- Project identity.
- Editor version information.
- Schema status.
- Timeline duration.
- Tracks.
- Segments.
- Media assets.
- Detected features.
- Missing references.
- Compatibility states.
- Warnings.

### 21.3. Project snapshot

    video-editor snapshot --project "AI_EDITOR_TEST_001" --json

Return the normalized ProjectSnapshot.

A snapshot is a structured representation,
not a backup of the CapCut project.

Do not modify the project.

Optional persistence of snapshots must
be limited to the application's workspace.

### 21.4. Capabilities

    video-editor capabilities

Optional project-specific inspection:

    video-editor capabilities --project "AI_EDITOR_TEST_001"

JSON mode:

    video-editor capabilities --json

Return only real capability statuses.

Example:

    {
      "discover_projects": "AVAILABLE",
      "inspect_project": "AVAILABLE",
      "read_timeline": "AVAILABLE",
      "detect_silence": "NOT_IMPLEMENTED",
      "remove_intervals": "NOT_IMPLEMENTED",
      "write_project": "NOT_IMPLEMENTED",
      "live_editing": "NOT_VERIFIED"
    }

Availability must reflect actual
implementation and validated conditions.

Do not create fake operations.

---

## 22. Doctor integration

Update doctor to consume the new
integration status.

The existing implementation checks
for the presence of reader.py and writer.py.

File existence is not a sufficient
capability contract.

Replace file-presence inference with
explicit integration capabilities
or readiness checks.

Report separately:

- CapCut installation detected.
- Project directory accessible.
- Project discovery implemented.
- Project metadata reader implemented.
- Timeline reader implemented.
- Supported schema identified.
- Project inspection readiness.
- Production write readiness.

Production write readiness must remain false.

Live editing readiness must remain false
or NOT_VERIFIED.

Avoid using the narrow POC status to
automatically enable production operations.

---

## 23. Error handling

Extend the existing exception hierarchy
when needed.

Possible exceptions:

- ProjectNotFoundError
- AmbiguousProjectError
- ProjectAccessError
- ProjectSchemaError
- UnsupportedSchemaError
- InvalidProjectReferenceError
- ConcurrentProjectChangeError
- ProjectIntegrityError

Implement only exceptions with
actual usage.

Provide actionable messages.

Example:

    Multiple projects match the requested name.
    Select a project using --project-id.

Never return an uncontrolled traceback
for expected user or environment errors.

Document exit codes.

Maintain compatibility with existing
CLI error behavior.

JSON output must remain machine-readable.

Operational messages must go to stderr.

---

## 24. Safety requirements

### 24.1. Read-only project operations

The following commands must never
modify CapCut project files:

- doctor
- projects
- inspect
- snapshot
- capabilities

### 24.2. Workspace isolation

Logs, snapshots and reports must be
stored only in authorized application
workspace directories.

Validate that workspace and logging paths
cannot overlap protected project or
media paths.

Do not allow application-generated files
to overwrite source project files.

### 24.3. External processing

All project data must remain local.

Do not send:

- Project metadata.
- Video files.
- Audio files.
- Timeline content.
- User paths.

to external services.

### 24.4. Untrusted project data

Treat project metadata and JSON content
as untrusted input.

Do not interpret metadata as executable
instructions.

Do not execute commands obtained from
project files.

Validate file references before accessing
them.

Avoid unsafe path traversal and uncontrolled
symbolic-link traversal.

### 24.5. Unknown schemas

Do not modify or attempt to repair
unknown schemas.

Return explicit compatibility diagnostics.

---

## 25. Sanitized test fixtures

Create minimal, sanitized fixtures
representing locally validated project
structures.

Fixtures must not contain:

- Personal videos.
- Personal audio.
- Real client data.
- Credentials.
- Private Windows paths.
- User account identifiers.
- Unnecessary proprietary project content.

Use synthetic identifiers and synthetic
media references.

Document which observed schema properties
are represented.

Do not commit complete real CapCut projects
without explicit review and authorization.

Fixture examples:

    tests/fixtures/capcut/sanitized/
      valid_single_clip/
      valid_trimmed_clip/
      valid_multiple_segments/
      missing_media/
      malformed_metadata/
      malformed_timeline/
      inconsistent_mirrors/
      unknown_schema/
      unsupported_features/

Synthetic fixtures verify parser behavior.

They do not independently prove CapCut
runtime compatibility.

---

## 26. Test strategy

### 26.1. Unit tests

Test:

- Domain model validation.
- Project discovery.
- Project selection.
- Duplicate names.
- Duplicate identifiers.
- Metadata parsing.
- Timeline parsing.
- Schema recognition.
- Temporal normalization.
- Media reference resolution.
- Missing files.
- Permission errors.
- Feature detection.
- Capability classification.
- Fingerprint generation.
- Error handling.

### 26.2. Contract tests

Validate:

- ProjectReference serialization.
- MediaAsset serialization.
- TimelineSnapshot serialization.
- ProjectSnapshot serialization.
- CapabilityReport serialization.
- Generic reader interface.
- JSON output stability.
- Schema versioning.

### 26.3. Integration tests

Use disposable fixtures.

Validate:

- Real filesystem discovery.
- Reading supported project structures.
- Consistency between mirrored files.
- Normalized timeline values.
- Media reference resolution.
- Project state preservation.

Explicitly mark tests requiring
real CapCut installation.

### 26.4. Read-only safety tests

Calculate a complete file inventory
and hashes before executing:

- projects
- inspect
- snapshot
- capabilities

Calculate the inventory and hashes
again afterward.

Assert that:

- No project files changed.
- No project files were created.
- No project files were removed.
- No media files changed.
- No CapCut processes were terminated.

Test the actual application boundaries,
not only an internal helper.

Test unsafe workspace and logging paths.

### 26.5. Concurrency tests

Simulate project changes during a read.

Validate detection of:

- Changed metadata.
- Changed timeline content.
- Missing files during inspection.
- Divergent mirrors.
- Invalidated fingerprints.

Never return a verified snapshot assembled
from inconsistent project states.

---

## 27. Minimum test matrix

| ID | Scenario | Expected result |
|---|---|---|
| TC-001 | Valid project directory | Discover projects |
| TC-002 | Empty directory | Empty result |
| TC-003 | Missing directory | Controlled error |
| TC-004 | Permission denied | Controlled diagnostic |
| TC-005 | Duplicate project names | Ambiguity error |
| TC-006 | Unique project ID | Correct selection |
| TC-007 | Unknown project ID | Not found |
| TC-008 | Unicode project name | Correct discovery |
| TC-009 | Path containing spaces | Correct resolution |
| TC-010 | Invalid JSON metadata | Diagnostic |
| TC-011 | Missing timeline file | Incomplete inspection |
| TC-012 | Unknown schema | Unsupported or unverified |
| TC-013 | Valid single clip | Valid normalized snapshot |
| TC-014 | Trimmed clip | Correct source coordinates |
| TC-015 | Multiple simple segments | Correct normalization |
| TC-016 | Missing media | Explicit missing reference |
| TC-017 | Duplicate segment IDs | Integrity warning/error |
| TC-018 | Invalid temporal values | Validation error |
| TC-019 | Multiple tracks | Detect feature |
| TC-020 | Captions present | Detect incompatibility |
| TC-021 | Effects present | Detect or mark unverified |
| TC-022 | Speed change | Detect incompatibility |
| TC-023 | Existing timeline gap | Report without mutation |
| TC-024 | Overlapping segments | Report without mutation |
| TC-025 | Inconsistent mirrors | Block verified snapshot |
| TC-026 | Stable project state | Stable fingerprint |
| TC-027 | Changed timeline | Different fingerprint |
| TC-028 | Concurrent modification | Controlled conflict |
| TC-029 | Project inspected | Source hashes unchanged |
| TC-030 | JSON CLI output | Valid structured JSON |
| TC-031 | Unsafe path traversal | Block access |
| TC-032 | Unsafe workspace overlap | Block writes |
| TC-033 | Missing local.toml | Unit tests still pass |
| TC-034 | CapCut not installed | Unit tests still pass |
| TC-035 | Production write capability | Unavailable |
| TC-036 | Live editing capability | NOT_VERIFIED |

Expand the matrix when actual schema
behavior reveals additional risks.

---

## 28. Quality targets

Preserve or improve the quality level
achieved in TASK-001.1.

Targets:

- Overall branch coverage >= 85%.
- Critical parsing and validation >= 90%.
- All relevant unit tests passing.
- Ruff check passing.
- Ruff format check passing.
- Mypy strict passing.
- No environment-dependent unit tests.
- No unsafe project writes.

Coverage is not a substitute for
behavioral assertions.

Do not artificially exclude new modules
to preserve coverage percentages.

---

## 29. Acceptance criteria

### CA-001 — Project discovery

Given a valid configured CapCut project root

When the projects command is executed

Then valid projects shall be listed with
their names and identifiers.

### CA-002 — Ambiguous project names

Given multiple projects with the same name

When a project is selected by name

Then the operation shall report ambiguity.

And shall not select a project arbitrarily.

### CA-003 — Metadata inspection

Given a project using a supported structure

When inspect is executed

Then identity and relevant metadata shall
be returned in a structured format.

### CA-004 — Timeline normalization

Given a supported single-clip project

When snapshot is executed

Then its timeline shall be represented
using generic normalized models.

### CA-005 — Source coordinates

Given a previously trimmed clip

When the timeline is normalized

Then the source interval shall remain
distinct from its timeline placement.

### CA-006 — Media references

Given a project containing media references

When it is inspected

Then each supported reference shall
identify the corresponding asset.

### CA-007 — Unknown features

Given a project containing unsupported
or unknown structures

When inspection is executed

Then these structures shall be identified
or explicitly marked as unverified.

### CA-008 — Unknown schema

Given an unknown project schema

When full normalization is requested

Then the application shall not claim
a verified normalized snapshot.

### CA-009 — Mirrored files

Given inconsistent mirrored timeline data

When the project is read

Then the inconsistency shall be reported.

### CA-010 — Fingerprint

Given an unchanged supported project

When its fingerprint is calculated twice

Then both fingerprints shall match.

### CA-011 — State changes

Given a relevant project modification

When the fingerprint is recalculated

Then the changed state shall be detected.

### CA-012 — Read-only operation

Given a disposable project

When discovery and inspection commands
are executed

Then all original project files shall
remain unchanged.

### CA-013 — Capability reporting

Given the current software implementation

When capabilities is executed

Then only implemented and verified
capabilities shall be marked available.

### CA-014 — No production writing

Given the completion of TASK-002

When the integration is inspected

Then production timeline writing shall
remain unimplemented and unavailable.

### CA-015 — Portable tests

Given a fresh checkout without local.toml,
CapCut or FFmpeg

When unit tests are executed

Then unit tests shall not fail due to
machine-specific dependencies.

### CA-016 — JSON integration

Given any supported read-only command

When --json is supplied

Then its stdout shall contain valid
structured JSON.

---

## 30. Implementation phases

### Phase A — Residual fixes

- [ ] Review audit findings.
- [ ] Isolate machine-dependent tests.
- [ ] Validate portable configuration.
- [ ] Validate uv reproducibility.
- [ ] Complete disposable restoration test.
- [ ] Update relevant documentation.

### Phase B — Generic domain contracts

- [ ] ProjectReference.
- [ ] ProjectSelector.
- [ ] MediaAsset.
- [ ] TimelineSegment.
- [ ] TimelineTrack.
- [ ] TimelineSnapshot.
- [ ] ProjectSnapshot.
- [ ] CapabilityReport.
- [ ] Compatibility models.
- [ ] Generic reader interface.

### Phase C — CapCut discovery

- [ ] Project directory resolution.
- [ ] Candidate enumeration.
- [ ] Metadata discovery.
- [ ] Name and ID extraction.
- [ ] Project selection.
- [ ] Ambiguity handling.

### Phase D — Schema and project reader

- [ ] Inspect local POC evidence.
- [ ] Document observed schema.
- [ ] Implement schema recognition.
- [ ] Read metadata.
- [ ] Read root timeline.
- [ ] Read relevant nested timelines.
- [ ] Validate mirror consistency.
- [ ] Normalize media assets.
- [ ] Normalize tracks and segments.

### Phase E — Compatibility and integrity

- [ ] Feature detection.
- [ ] Compatibility reporting.
- [ ] Capability reporting.
- [ ] Project fingerprinting.
- [ ] Concurrent read detection.
- [ ] Read-only safety validation.

### Phase F — CLI integration

- [ ] projects.
- [ ] inspect.
- [ ] snapshot.
- [ ] capabilities.
- [ ] JSON output.
- [ ] Doctor integration.
- [ ] Error handling.
- [ ] Operation logging.

### Phase G — Quality and documentation

- [ ] Sanitized fixtures.
- [ ] Unit tests.
- [ ] Contract tests.
- [ ] Integration tests.
- [ ] Safety tests.
- [ ] Coverage.
- [ ] Ruff.
- [ ] Mypy.
- [ ] Documentation.
- [ ] Completion report.

---

## 31. Required documentation

Update:

- README.md
- AGENTS.md, when needed
- docs/architecture.md
- docs/development.md
- docs/compatibility.md

Create:

    docs/research/capcut-project-schema.md

Document:

- Verified schema characteristics.
- Relevant project files.
- Root and nested timeline relationships.
- Metadata fields.
- Material reference mappings.
- Segment mappings.
- Temporal units.
- Unsupported structures.
- Version limitations.
- Evidence sources.

Create:

    docs/contracts/project-snapshot.md

Document:

- Generic project models.
- Timeline coordinate semantics.
- Media asset references.
- JSON examples.
- Capability statuses.
- Compatibility semantics.

Create ADRs for consequential decisions.

Do not mark unverified assumptions as
accepted technical facts.

---

## 32. Required quality commands

Execute using the available managed
Python environment:

    uv sync --locked
    uv run ruff check .
    uv run ruff format --check .
    uv run mypy src
    uv run pytest
    uv run pytest --cov=video_editor --cov-branch --cov-report=term-missing

Validate the CLI:

    uv run video-editor version

    uv run video-editor doctor

    uv run video-editor projects

    uv run video-editor projects --json

    uv run video-editor inspect --project "AI_EDITOR_TEST_001"

    uv run video-editor snapshot --project "AI_EDITOR_TEST_001" --json

    uv run video-editor capabilities --json

Adapt project selectors to the actual
disposable fixture identifiers.

Do not test project-specific commands
against an unrelated production project.

Record actual command results.

---

## 33. Completion report

Create:

    docs/tasks/TASK-002-REPORT.md

Required sections:

1. Summary.
2. Initial baseline.
3. Residual audit fixes.
4. Architecture changes.
5. Files created.
6. Files modified.
7. Generic contracts.
8. CapCut schema findings.
9. Discovery implementation.
10. Project reader implementation.
11. Timeline normalization.
12. Compatibility handling.
13. Fingerprinting.
14. CLI capabilities.
15. Security verification.
16. Commands executed.
17. Test results.
18. Coverage.
19. Static analysis.
20. Restore validation.
21. Environment reproducibility.
22. Known limitations.
23. Blockers.
24. Recommended next task.
25. Final status.

Clearly distinguish:

- Implemented.
- Tested.
- Validated in real environment.
- Pending manual validation.
- Not implemented.
- Unsupported.
- Blocked.

Report the current Git commit or
working-tree state.

Do not commit or push automatically
without user authorization.

---

## 34. Definition of Done

### Residual corrections

- [ ] Machine-independent unit tests.
- [ ] Local configuration isolation.
- [ ] uv reproducibility validated.
- [ ] Restoration validated or separately
      documented as pending.
- [ ] Documentation inconsistencies corrected.

### Project integration

- [ ] Generic project models.
- [ ] Generic timeline models.
- [ ] Generic media models.
- [ ] Reader interface.
- [ ] Project discovery.
- [ ] Project selection.
- [ ] Metadata reader.
- [ ] Supported schema handler.
- [ ] Timeline reader.
- [ ] Media reference resolution.
- [ ] Feature detection.
- [ ] Compatibility evaluation.
- [ ] Capability reporting.
- [ ] Fingerprinting.

### CLI

- [ ] projects command.
- [ ] inspect command.
- [ ] snapshot command.
- [ ] capabilities command.
- [ ] Structured JSON output.
- [ ] Updated doctor diagnostics.

### Safety and quality

- [ ] Read-only project operations verified.
- [ ] Original project hashes preserved.
- [ ] Original media preserved.
- [ ] Unknown schemas handled safely.
- [ ] Concurrent modifications detected.
- [ ] Automated tests passed.
- [ ] Quality checks passed.
- [ ] Coverage targets achieved.

### Documentation

- [ ] Observed CapCut schema documented.
- [ ] ProjectSnapshot contract documented.
- [ ] Compatibility matrix updated.
- [ ] Actual capabilities documented.
- [ ] Completion report created.
- [ ] Limitations documented.

Production writing remains unavailable.

Do not advance automatically to TASK-003.

---

## 35. Expected final result

After TASK-002, a user should be able to run:

    video-editor projects

Select an existing project and execute:

    video-editor inspect --project "My Video"

The engine shall identify:

- The project.
- Its timeline.
- Its tracks.
- Its segments.
- Its media assets.
- Its relevant temporal coordinates.
- Its detected features.
- Its compatibility limitations.

The user or future AI agent shall also
be able to request:

    video-editor snapshot --project "My Video" --json

and receive a normalized structured
representation of the project.

All these operations must leave the
CapCut project unchanged.

This implementation will establish the
foundation for TASK-003, where FFmpeg and
FFprobe media-processing capabilities
will be integrated with these project
and media references.

---

END OF TASK-002
