"""Typed, read-only diagnostics for local development and media prerequisites."""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
from importlib.util import find_spec
from pathlib import Path
from typing import Literal

import psutil
from pydantic import BaseModel, ConfigDict, Field

from video_editor import __version__
from video_editor.core.config import Settings
from video_editor.integrations.capcut.compatibility import capability_report
from video_editor.integrations.capcut.discovery import effective_projects_directory

CheckStatus = Literal["PASSED", "WARNING", "FAILED", "NOT_DETECTED", "NOT_VERIFIED"]
CompatibilityStatus = Literal["NOT_VERIFIED", "LIVE_SUPPORTED", "OFFLINE_ONLY", "UNSUPPORTED"]


class ReportModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CheckResult(ReportModel):
    status: CheckStatus
    message: str
    path: str | None = None
    details: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class ToolDiagnostic(CheckResult):
    executable: str
    executable_found: bool
    executed: bool
    exit_code: int | None = None
    version: str | None = None
    error_type: str | None = None

    @property
    def operational(self) -> bool:
        return self.executed and self.exit_code == 0 and self.status == "PASSED"


class PlatformDiagnostic(ReportModel):
    system: str
    release: str
    version: str
    architecture: str
    python: str


class WorkspaceDiagnostic(ReportModel):
    directory: CheckResult
    disk_space: CheckResult
    effective_path: str
    exists: bool
    creation_base: str | None
    free_bytes: int | None


class ProjectsDiagnostic(ReportModel):
    directory: CheckResult
    readable: bool
    writable: bool
    effective_path: str | None


class CapCutDiagnostic(ReportModel):
    installation: CheckResult
    version: CheckResult
    version_value: str | None
    version_source: str | None
    processes: CheckResult
    process_names: list[str]
    projects: ProjectsDiagnostic
    compatibility: CompatibilityStatus
    project_discovery_implemented: bool
    project_metadata_reader_implemented: bool
    timeline_reader_implemented: bool
    supported_schema_handler_implemented: bool
    cut_planning_implemented: bool
    offline_writer_implemented: bool
    mcp_server_implemented: bool
    production_write_ready: bool
    live_editing_status: str


class Readiness(ReportModel):
    development_ready: bool
    media_analysis_ready: bool
    project_inspection_ready: bool
    project_editing_ready: bool
    reasons: dict[str, list[str]]


class ConfigurationSummary(ReportModel):
    source: str
    local_only: bool
    execution_mode: str
    workspace: str
    log_directory: str
    ffmpeg_executable: str
    ffprobe_executable: str
    capcut_version: str | None
    projects_directory: str | None


class DiagnosticReport(ReportModel):
    operation_id: str
    project_version: str
    overall_status: CheckStatus
    platform: PlatformDiagnostic
    configuration: ConfigurationSummary
    tools: dict[str, ToolDiagnostic]
    workspace: WorkspaceDiagnostic
    capcut: CapCutDiagnostic
    logging: CheckResult
    checks: dict[str, CheckResult]
    readiness: Readiness


def _first_version_line(stdout: str, stderr: str) -> str | None:
    for line in (stdout + "\n" + stderr).splitlines():
        candidate = line.strip()
        if candidate and re.search(r"\bversion\b", candidate, re.IGNORECASE):
            return candidate[:300]
    return None


def _tool_check(executable: str) -> ToolDiagnostic:
    try:
        path = shutil.which(executable)
    except (OSError, ValueError) as exc:
        return ToolDiagnostic(
            status="FAILED",
            message="The configured executable could not be resolved.",
            executable=executable,
            executable_found=False,
            executed=False,
            error_type=type(exc).__name__,
        )
    if path is None:
        return ToolDiagnostic(
            status="NOT_DETECTED",
            message="Executable was not found on PATH or at the configured path.",
            executable=executable,
            executable_found=False,
            executed=False,
        )
    try:
        completed = subprocess.run(
            [path, "-version"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        return ToolDiagnostic(
            status="FAILED",
            message="Executable did not return within the 8 second timeout.",
            executable=executable,
            executable_found=True,
            executed=False,
            path=path,
            error_type="TimeoutExpired",
        )
    except PermissionError as exc:
        return ToolDiagnostic(
            status="FAILED",
            message="Executable was found but permission to run it was denied.",
            executable=executable,
            executable_found=True,
            executed=False,
            path=path,
            error_type=type(exc).__name__,
        )
    except OSError as exc:
        return ToolDiagnostic(
            status="FAILED",
            message="Executable was found but the operating system could not start it.",
            executable=executable,
            executable_found=True,
            executed=False,
            path=path,
            error_type=type(exc).__name__,
        )

    version = _first_version_line(completed.stdout or "", completed.stderr or "")
    if completed.returncode != 0:
        status: CheckStatus = "FAILED"
        message = f"Executable returned a non-zero exit code ({completed.returncode})."
    elif version is None:
        status = "WARNING"
        message = "Executable ran successfully, but no version line was identified."
    else:
        status = "PASSED"
        message = "Executable ran successfully and reported a version."
    return ToolDiagnostic(
        status=status,
        message=message,
        executable=executable,
        executable_found=True,
        executed=True,
        path=path,
        exit_code=completed.returncode,
        version=version,
    )


def _capcut_installation() -> tuple[CheckResult, Path | None]:
    roots = (os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", ""))
    candidates = [
        candidate
        for root in roots
        if root
        for candidate in (
            Path(root) / "CapCut" / "Apps" / "CapCut.exe",
            Path(root) / "Programs" / "CapCut" / "CapCut.exe",
            Path(root) / "ByteDance" / "CapCut" / "CapCut.exe",
        )
    ]
    for path in candidates:
        try:
            if path.is_file():
                return (
                    CheckResult(
                        status="PASSED",
                        message=(
                            "CapCut executable was found; this does not verify integration "
                            "compatibility."
                        ),
                        path=str(path),
                    ),
                    path,
                )
        except OSError:
            continue
    return (
        CheckResult(
            status="NOT_DETECTED",
            message="CapCut executable was not found in the checked installation locations.",
        ),
        None,
    )


def _process_check() -> tuple[CheckResult, list[str]]:
    names: set[str] = set()
    try:
        for process in psutil.process_iter(["name"]):
            name = process.info.get("name")
            if name and "capcut" in name.casefold():
                names.add(name)
    except psutil.Error as exc:
        return (
            CheckResult(
                status="WARNING",
                message=(
                    "Process inspection was incomplete because Windows denied or failed a query."
                ),
                details={"error_type": type(exc).__name__},
            ),
            sorted(names),
        )
    ordered_names = sorted(names)
    return (
        CheckResult(
            status="WARNING" if ordered_names else "PASSED",
            message=(
                "CapCut process detected; direct project-file writes remain prohibited."
                if ordered_names
                else "No CapCut process was detected in this process snapshot."
            ),
            details={"process_count": len(ordered_names)},
        ),
        ordered_names,
    )


def _nearest_existing_directory(path: Path) -> Path | None:
    candidate = path
    while not candidate.exists() and candidate != candidate.parent:
        candidate = candidate.parent
    if candidate.is_dir():
        return candidate
    return None


def _workspace_check(path: Path) -> tuple[WorkspaceDiagnostic, bool]:
    exists = path.exists()
    if exists and not path.is_dir():
        directory_check = CheckResult(
            status="FAILED",
            message="Workspace path exists but is not a directory.",
            path=str(path),
        )
        creation_base = None
        can_write = False
    elif exists:
        can_write = os.access(path, os.W_OK)
        directory_check = CheckResult(
            status="PASSED" if can_write else "FAILED",
            message=(
                "Workspace exists and the process has write access."
                if can_write
                else "Workspace exists but the process does not have write access."
            ),
            path=str(path),
        )
        creation_base = str(path)
    else:
        ancestor = _nearest_existing_directory(path.parent)
        can_write = bool(ancestor and os.access(ancestor, os.W_OK))
        directory_check = CheckResult(
            status="PASSED" if can_write else "FAILED",
            message=(
                "Workspace is absent; its nearest existing parent appears writable. "
                "No files were created."
                if can_write
                else "Workspace is absent and no writable existing parent was found."
            ),
            path=str(path),
        )
        creation_base = str(ancestor) if ancestor else None

    free_bytes: int | None = None
    if creation_base is None:
        disk_check = CheckResult(
            status="FAILED",
            message=(
                "Available disk space could not be checked because no existing directory was found."
            ),
        )
    else:
        try:
            usage = shutil.disk_usage(creation_base)
            free_bytes = usage.free
            disk_check = CheckResult(
                status="PASSED" if free_bytes > 0 else "FAILED",
                message="Disk space checked on the workspace volume.",
                path=creation_base,
                details={"free_bytes": free_bytes, "total_bytes": usage.total},
            )
        except OSError as exc:
            disk_check = CheckResult(
                status="FAILED",
                message="Disk space could not be queried.",
                path=creation_base,
                details={"error_type": type(exc).__name__},
            )
    return (
        WorkspaceDiagnostic(
            directory=directory_check,
            disk_space=disk_check,
            effective_path=str(path),
            exists=exists,
            creation_base=creation_base,
            free_bytes=free_bytes,
        ),
        can_write,
    )


def _projects_check(path: Path | None) -> ProjectsDiagnostic:
    if path is None:
        result = CheckResult(
            status="NOT_DETECTED",
            message="No CapCut projects directory was configured or discovered.",
        )
        return ProjectsDiagnostic(
            directory=result, readable=False, writable=False, effective_path=None
        )
    try:
        if not path.exists():
            result = CheckResult(
                status="NOT_DETECTED",
                message="Configured CapCut projects directory does not exist.",
                path=str(path),
            )
            return ProjectsDiagnostic(
                directory=result, readable=False, writable=False, effective_path=str(path)
            )
        if not path.is_dir():
            result = CheckResult(
                status="FAILED",
                message="Configured CapCut projects path is not a directory.",
                path=str(path),
            )
            return ProjectsDiagnostic(
                directory=result, readable=False, writable=False, effective_path=str(path)
            )
        with os.scandir(path) as entries:
            next(entries, None)
    except PermissionError:
        result = CheckResult(
            status="FAILED",
            message="Permission to read the CapCut projects directory was denied.",
            path=str(path),
            details={"error_type": "PermissionError"},
        )
        return ProjectsDiagnostic(
            directory=result, readable=False, writable=False, effective_path=str(path)
        )
    except OSError as exc:
        result = CheckResult(
            status="FAILED",
            message="The CapCut projects directory could not be read.",
            path=str(path),
            details={"error_type": type(exc).__name__},
        )
        return ProjectsDiagnostic(
            directory=result, readable=False, writable=False, effective_path=str(path)
        )

    result = CheckResult(
        status="PASSED",
        message="Projects directory is readable; no files were opened or modified.",
        path=str(path),
    )
    return ProjectsDiagnostic(
        directory=result,
        readable=True,
        writable=os.access(path, os.W_OK),
        effective_path=str(path),
    )


def _default_projects_directory(settings: Settings) -> Path | None:
    return effective_projects_directory(settings.integrations.capcut.projects_directory)


def _version_check(version: str | None) -> CheckResult:
    if version is None:
        return CheckResult(
            status="NOT_VERIFIED",
            message=(
                "CapCut application version is unknown; executable file metadata is not "
                "treated as the app version."
            ),
        )
    return CheckResult(
        status="NOT_VERIFIED",
        message=(
            "Version was supplied through local configuration; runtime version was not "
            "independently read from the app."
        ),
        details={"reported_version": version, "source": "configuration"},
    )


def run_doctor(
    settings: Settings,
    operation_id: str,
    logging_file_available: bool,
    config_source: str,
) -> DiagnosticReport:
    """Return full diagnostics without writing to project or media files."""
    platform_check = PlatformDiagnostic(
        system=platform.system(),
        release=platform.release(),
        version=platform.version(),
        architecture=platform.machine(),
        python=platform.python_version(),
    )
    tools = {
        "ffmpeg": _tool_check(settings.tools.ffmpeg.executable),
        "ffprobe": _tool_check(settings.tools.ffprobe.executable),
    }
    workspace, workspace_writable = _workspace_check(settings.workspace.directory)
    capcut_installation, _install_path = _capcut_installation()
    process_result, process_names = _process_check()

    capcut_projects_path = _default_projects_directory(settings)
    projects = _projects_check(capcut_projects_path)
    mcp_available = find_spec("mcp") is not None
    capcut_version = settings.integrations.capcut.version
    version_result = _version_check(capcut_version)
    compatibility: CompatibilityStatus = "NOT_VERIFIED"

    integration_report = capability_report()
    integration_statuses = {
        item.capability_name: item.status for item in integration_report.capabilities
    }
    discovery_implemented = integration_statuses.get("discover_projects") == "AVAILABLE"
    metadata_reader_implemented = integration_statuses.get("inspect_project") == "AVAILABLE"
    timeline_reader_implemented = integration_statuses.get("read_timeline") == "AVAILABLE"
    schema_handler_implemented = integration_statuses.get("recognize_schema") == "AVAILABLE"
    cut_planning_implemented = integration_statuses.get("plan_cuts") == "AVAILABLE"
    offline_writer_implemented = True

    logging_result = CheckResult(
        status="PASSED" if logging_file_available else "WARNING",
        message=(
            "UTF-8 log file is available in the workspace."
            if logging_file_available
            else "File logging is unavailable; diagnostics continued with stderr logging only."
        ),
        path=str(settings.logging.directory / "video-editor.log")
        if logging_file_available
        else None,
    )
    checks: dict[str, CheckResult] = {
        "python": CheckResult(
            status="PASSED"
            if tuple(map(int, platform_check.python.split(".")[:2])) >= (3, 12)
            else "FAILED",
            message=f"Python {platform_check.python} is used by this process.",
        ),
        "workspace": workspace.directory,
        "workspace_disk_space": workspace.disk_space,
        "ffmpeg": tools["ffmpeg"],
        "ffprobe": tools["ffprobe"],
        "capcut_installation": capcut_installation,
        "capcut_version": version_result,
        "capcut_processes": process_result,
        "capcut_projects_directory": projects.directory,
        "capcut_projects_write_access": CheckResult(
            status=(
                "PASSED"
                if projects.writable
                else "WARNING"
                if projects.readable
                else "NOT_DETECTED"
            ),
            message=(
                "Write permission is present according to the operating system. "
                "No project was written."
                if projects.writable
                else "Project-directory write permission is unavailable or could not be checked."
            ),
            path=projects.effective_path,
        ),
        "mcp_sdk": CheckResult(
            status="PASSED" if mcp_available else "NOT_DETECTED",
            message=(
                "The official MCP Python SDK is importable."
                if mcp_available
                else "The MCP Python SDK is not installed in this runtime."
            ),
        ),
        "capcut_compatibility": CheckResult(
            status="NOT_VERIFIED",
            message=(
                "The disposable writer opened in CapCut; playback, save/reopen, and "
                "live editing remain unverified. "
                "read-only capabilities are reported separately."
            ),
        ),
        "capcut_project_discovery": CheckResult(
            status="PASSED" if discovery_implemented else "NOT_VERIFIED",
            message="Project discovery is implemented through the CapCut adapter.",
        ),
        "capcut_metadata_reader": CheckResult(
            status="PASSED" if metadata_reader_implemented else "NOT_VERIFIED",
            message="Read-only project metadata inspection is implemented.",
        ),
        "capcut_timeline_reader": CheckResult(
            status="PASSED" if timeline_reader_implemented else "NOT_VERIFIED",
            message="A read-only timeline reader is implemented for the observed schema.",
        ),
        "capcut_supported_schema": CheckResult(
            status="PASSED" if schema_handler_implemented else "NOT_VERIFIED",
            message="A versioned handler for the locally observed schema is implemented.",
        ),
        "capcut_cut_planning": CheckResult(
            status="PASSED" if cut_planning_implemented else "NOT_VERIFIED",
            message="Generic original-coordinate cut planning is implemented.",
        ),
        "capcut_offline_writer": CheckResult(
            status="NOT_VERIFIED",
            message=(
                "The disposable project opened in CapCut; playback and persistence "
                "validation are pending."
            ),
        ),
        "logging": logging_result,
    }

    development_reasons: list[str] = []
    python_ready = checks["python"].status == "PASSED"
    if not python_ready:
        development_reasons.append("Python 3.12 or newer is required.")
    if not workspace_writable:
        development_reasons.append(
            "The workspace is not writable or creatable from its existing parent."
        )
    if workspace.disk_space.status != "PASSED":
        development_reasons.append("Available workspace volume space could not be confirmed.")
    development_ready = (
        python_ready and workspace_writable and workspace.disk_space.status == "PASSED"
    )

    media_ready = tools["ffmpeg"].operational and tools["ffprobe"].operational
    media_reasons = []
    if not tools["ffmpeg"].operational:
        media_reasons.append("FFmpeg did not pass the executable and version check.")
    if not tools["ffprobe"].operational:
        media_reasons.append("FFprobe did not pass the executable and version check.")

    project_inspection_ready = (
        settings.integrations.capcut.enabled
        and projects.readable
        and discovery_implemented
        and metadata_reader_implemented
        and timeline_reader_implemented
        and schema_handler_implemented
    )
    inspection_reasons: list[str] = []
    if not projects.readable:
        inspection_reasons.append("The CapCut projects directory is not readable.")
    if not settings.integrations.capcut.enabled:
        inspection_reasons.append("CapCut integration is disabled in configuration.")
    if not metadata_reader_implemented:
        inspection_reasons.append("No read-only CapCut metadata reader is available.")
    if not timeline_reader_implemented or not schema_handler_implemented:
        inspection_reasons.append("The supported CapCut timeline schema handler is unavailable.")

    project_editing_ready = False
    editing_reasons: list[str] = []
    editing_reasons.append(
        "Offline writing is implemented but remains NOT_VERIFIED pending CapCut validation."
    )

    reasons = {
        "development_ready": development_reasons,
        "media_analysis_ready": media_reasons,
        "project_inspection_ready": inspection_reasons,
        "project_editing_ready": editing_reasons,
    }
    readiness = Readiness(
        development_ready=development_ready,
        media_analysis_ready=media_ready,
        project_inspection_ready=project_inspection_ready,
        project_editing_ready=project_editing_ready,
        reasons=reasons,
    )

    if not development_ready:
        overall_status: CheckStatus = "FAILED"
    elif any(
        result.status in ("WARNING", "FAILED", "NOT_DETECTED", "NOT_VERIFIED")
        for result in checks.values()
    ):
        overall_status = "WARNING"
    else:
        overall_status = "PASSED"

    return DiagnosticReport(
        operation_id=operation_id,
        project_version=__version__,
        overall_status=overall_status,
        platform=platform_check,
        configuration=ConfigurationSummary(
            source=config_source,
            local_only=settings.application.local_only,
            execution_mode=settings.integrations.capcut.execution_mode,
            workspace=str(settings.workspace.directory),
            log_directory=str(settings.logging.directory),
            ffmpeg_executable=settings.tools.ffmpeg.executable,
            ffprobe_executable=settings.tools.ffprobe.executable,
            capcut_version=capcut_version,
            projects_directory=str(capcut_projects_path) if capcut_projects_path else None,
        ),
        tools=tools,
        workspace=workspace,
        capcut=CapCutDiagnostic(
            installation=capcut_installation,
            version=version_result,
            version_value=capcut_version,
            version_source="configuration" if capcut_version else None,
            processes=process_result,
            process_names=process_names,
            projects=projects,
            compatibility=compatibility,
            project_discovery_implemented=discovery_implemented,
            project_metadata_reader_implemented=metadata_reader_implemented,
            timeline_reader_implemented=timeline_reader_implemented,
            supported_schema_handler_implemented=schema_handler_implemented,
            cut_planning_implemented=cut_planning_implemented,
            offline_writer_implemented=offline_writer_implemented,
            mcp_server_implemented=True,
            production_write_ready=False,
            live_editing_status="NOT_VERIFIED",
        ),
        logging=logging_result,
        checks=checks,
        readiness=readiness,
    )
