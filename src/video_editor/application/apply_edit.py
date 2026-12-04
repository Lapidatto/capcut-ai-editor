"""Application service for guarded CapCut project persistence."""

from video_editor.core.models.editing import CutPlan, EditOperationResult
from video_editor.integrations.capcut.writer import CapCutProjectWriter


def apply_cut_plan(
    writer: CapCutProjectWriter,
    plan: CutPlan,
    *,
    dry_run: bool = False,
) -> EditOperationResult:
    """Apply a serialized or newly planned edit, or validate it without writes."""
    return writer.apply(plan, dry_run=dry_run)
