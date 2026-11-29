# CapCut Integration Research Spike

Research date: 2026-11-29

## Findings

No official public CapCut Desktop automation API was established in the sources reviewed. Public community tools commonly generate or modify local draft files (often JSON such as `draft_content.json`) and describe the schema as undocumented and version-sensitive. This is evidence of a community technique, not a supported CapCut contract.

Candidates reviewed:

- [mynrd/capcut_mcp](https://github.com/mynrd/capcut_mcp): community MCP implementation that rewrites project files; its own documentation notes version-specific confirmation and an undocumented format.
- [yeroshalmiariel-ai/capcut-mcp](https://github.com/yeroshalmiariel-ai/capcut-mcp): community project-file generation and editing; it states there is no public API and does not drive the running application.
- [pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft): community draft-generation library for the related Jianying/CapCut project ecosystem; compatibility with this installed editor build was not validated.

Official CapCut product/API status could not be verified from authoritative developer documentation during this spike. No claim of official integration is made.

## Local Evidence

CapCut is installed and running. Its default project directory exists, but no project directories were present at inspection time. The executable's Windows file version is `1.0.0.000000`; that is not enough to identify the editor's own compatibility version.

## Decision and Compatibility

Status: `NOT_VERIFIED`. No project schema was inspected and no write experiment was performed. The editor was open and the environment had no disposable project, so a safe proof of concept could not be run. No community package was installed or executed.

## Next Validation

For a later research task, create a new disposable project manually in CapCut, close the editor normally, copy the disposable project to a separate experiment area, and validate any candidate parser against that copy. Do not test writes until a schema-specific backup and restore process and target version are understood. Reopen and save only the disposable project in CapCut and record the exact editor version.
