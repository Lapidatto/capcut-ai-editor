# Sanitized CapCut fixtures

`valid_single_clip/` is a minimal synthetic project using only the structures
observed in the local CapCut 9.9.0 POC: `draft_meta_info.json`, root
`draft_content.json`, a mirrored `Timelines/<id>/draft_content.json`, one video
track, one segment, one video material, integer microsecond intervals, and an
editor-reported embedded-audio flag. The media file is an empty synthetic
placeholder; tests only check its path and existence and never invoke FFmpeg or
FFprobe.

Tests copy this fixture into `tmp_path` and mutate the copy to model trimmed
clips, multiple segments, missing media, malformed metadata/timeline data,
inconsistent mirrors, unknown schemas, and unsupported feature structures.
No actual CapCut project, private path, or personal media is stored here.
