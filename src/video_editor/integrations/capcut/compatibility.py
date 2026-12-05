"""CapCut integration and operation capability classification."""

from __future__ import annotations

from video_editor.core.models.capabilities import CapabilityReport, CapabilityResult
from video_editor.core.models.project import ProjectCompatibility, ProjectReference
from video_editor.integrations.capcut.normalizer import NormalizationResult


def capability_report(
    project: ProjectReference | None = None,
    *,
    schema_supported: bool | None = None,
) -> CapabilityReport:
    """Report only implemented operations and explicit non-implemented work."""
    root_available = project is not None and project.discovery_status == "AVAILABLE"
    schema_available = schema_supported is not False and (project is None or root_available)
    return CapabilityReport(
        editor="CapCut Desktop",
        project_id=project.project_id if project else None,
        capabilities=[
            CapabilityResult(
                capability_name="discover_projects",
                status="AVAILABLE",
                reason="Bounded discovery reads only immediate draft directories and metadata.",
                constraints=["Uses the configured project root or Windows default candidate."],
            ),
            CapabilityResult(
                capability_name="inspect_project",
                status="AVAILABLE" if project is None or root_available else "BLOCKED",
                reason=(
                    "Read-only metadata inspection is implemented."
                    if project is None or root_available
                    else "A unique, accessible project reference is required."
                ),
                constraints=["No project file is modified."],
            ),
            CapabilityResult(
                capability_name="read_timeline",
                status="AVAILABLE" if schema_available else "NOT_VERIFIED",
                reason=(
                    "The observed mirrored CapCut timeline structure was recognized."
                    if schema_available
                    else (
                        "Timeline normalization requires the recognized schema "
                        "and consistent mirrors."
                    )
                ),
                constraints=["Supports only the locally observed draft structure."],
            ),
            CapabilityResult(
                capability_name="project_fingerprint",
                status="AVAILABLE" if project is None or root_available else "BLOCKED",
                reason="SHA-256 covers relevant project JSON; source media is excluded.",
            ),
            CapabilityResult(
                capability_name="recognize_schema",
                status="AVAILABLE",
                reason=(
                    "A versioned structural handler for the locally observed "
                    "CapCut draft is implemented."
                ),
                constraints=["Recognition does not imply that every CapCut project is supported."],
            ),
            CapabilityResult(
                capability_name="probe_media",
                status="AVAILABLE",
                reason="Local, read-only media inspection via FFprobe is implemented.",
                constraints=["Requires a configured, operational FFprobe executable."],
            ),
            CapabilityResult(
                capability_name="detect_silence",
                status="AVAILABLE",
                reason="Local, read-only silence detection via FFmpeg is implemented.",
                constraints=["Requires a configured, operational FFmpeg executable."],
            ),
            CapabilityResult(
                capability_name="analyze_project_silence",
                status="AVAILABLE",
                reason="Read-only silence mapping to supported project segments is implemented.",
                constraints=["Only validated single-video-track, 1x projects are supported."],
            ),
            CapabilityResult(
                capability_name="remove_silence",
                status="NOT_VERIFIED",
                reason=(
                    "The unified workflow is implemented and the user confirmed TASK-005 "
                    "manual validation. The validated CapCut build, project schema, and "
                    "scenario were not specified, so writer compatibility remains unverified."
                ),
                constraints=[
                    "Requires an eligible single-video-track project, operational FFmpeg/FFprobe, "
                    "CapCut closed, and the writer's supported build and backup checks."
                ],
            ),
            CapabilityResult(
                capability_name="plan_cuts",
                status="AVAILABLE" if schema_available else "BLOCKED",
                reason="Generic original-coordinate cut planning is implemented.",
                constraints=[
                    "Requires a continuous 1x video timeline and matching media frame rate."
                    " CFR presentation timestamps must be verifiably constant."
                ],
            ),
            CapabilityResult(
                capability_name="remove_intervals",
                status="NOT_VERIFIED",
                reason="Generic interval transformation and Ripple Delete are implemented.",
                constraints=["Project mutation remains unverified pending CapCut validation."],
            ),
            CapabilityResult(
                capability_name="write_project",
                status="NOT_VERIFIED",
                reason=(
                    "Offline writing is implemented; the production adapter still needs validation."
                ),
                constraints=[
                    "Requires CapCut 9.9.0.4252, CapCut closed, an eligible project, "
                    "an exact project path, constant frame timestamps, and a verified backup."
                ],
            ),
            CapabilityResult(
                capability_name="live_editing",
                status="NOT_VERIFIED",
                reason="No safe live CapCut mechanism has been validated.",
            ),
        ],
    )


def project_compatibility(result: NormalizationResult) -> ProjectCompatibility:
    """Keep readability separate from preliminary workflow eligibility."""
    return ProjectCompatibility(
        metadata_read_status="AVAILABLE",
        timeline_read_status="AVAILABLE",
        schema_status="SUPPORTED",
        offline_poc_status="OFFLINE_ONLY",
        production_write_status="NOT_VERIFIED",
        live_write_status="NOT_VERIFIED",
        detected_features=list(result.features),
        blocking_reasons=list(result.blockers),
        warnings=list(result.warnings),
        preliminary_silence_profile_status=result.preliminary_silence_status,
    )
