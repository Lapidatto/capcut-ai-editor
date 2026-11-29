# CapCut project schema observations

## Evidence boundary

The only locally observed schema is a CapCut Desktop project from the user-reported 9.9.0 release family (installed application folder observed as `9.9.0.4252`). The project used for the offline proof of concept was disposable. Its pre-cut project copy and source were preserved; the copy was restored and reopened in CapCut during Stage 0, and its baseline was restored again after the app closed. CapCut changed four metadata/support files during its open-and-play check; those files were preserved as evidence before the final restore. No source media was changed.

This evidence does not prove compatibility with all 9.9.0 projects, other versions, or live editing. Runtime version was not independently read from the About dialog. Production writes remain unavailable and live editing is `NOT_VERIFIED`.

## Observed structure

- `draft_meta_info.json` contains project `draft_id`, `draft_name`, and create/modified timestamps. The metadata project ID is not assumed to equal the root timeline ID.
- Root `draft_content.json` contains the timeline ID, duration in integer microseconds, frame rate, canvas configuration, tracks, and materials.
- Exactly one supported mirror was observed at `Timelines/<root-timeline-id>/draft_content.json`; its ID and normalized content agree with the root timeline file.
- Tracks contain IDs, types, and segments. Segment source and target intervals use integer microseconds. The video material ID referenced by a segment maps to a video entry in `materials`.
- Video material metadata reports an absolute media path, duration, dimensions, and whether the source contains audio. The adapter treats this as editor-reported metadata and does not probe or hash the media.
- The narrow POC involved one 30 fps video track, one simple 1x source, and an embedded audio indicator. It does not validate effects, transitions, captions, keyframes, multitrack mixes, non-1x speed, or rendered exports.

## Handler behavior

The versioned handler ID is `capcut-desktop-draft-v1`. It reads metadata plus root/nested JSON, checks schema shape and mirror consistency, then normalizes into generic timeline/media contracts. It rejects unsafe project paths, symbolic-link project files, oversized JSON, unstable reads, and inconsistent mirrors. Unknown features are retained as reported where possible and block the preliminary simple-silence profile; they do not authorize edits.

Sanitized synthetic fixtures validate the parser and error paths. They are not independent CapCut runtime compatibility evidence.
