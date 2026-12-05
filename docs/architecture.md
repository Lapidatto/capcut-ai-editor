# Architecture

## Purpose

AI Video Editor is a single local-first engine for reusable video editing automation. Its capabilities will expand over time; silence removal is only a candidate for the first functional editing feature.

## Responsibilities

- **AI agent:** interpret intent, choose skills and capabilities, set parameters, and coordinate operations.
- **Skills:** document editing strategies and combine capabilities; they do not reimplement deterministic engine operations.
- **Engine:** validate inputs, analyze and process media, manage project/timeline operations, enforce safety, and return structured results. The engine works without an LLM.
- **Adapters:** communicate with CapCut or future editors while keeping editor-specific formats outside core logic.

## Module Boundaries

`core/` owns configuration, shared types, and errors. `application/` orchestrates use cases. `audio/` contains editor-independent FFprobe and FFmpeg processing. `editing/` contains editor-independent interval normalization and deterministic timeline planning. `integrations/` contains editor adapters, including the CapCut project reader and guarded offline writer. `services/` holds cross-cutting functions such as minimal backup. `cli/` is only an interface.

The CLI and MCP STDIO server are interfaces. The MCP server calls the same application use cases directly and does not launch the CLI or own editing rules. Modules are added as concrete capabilities enter scope, without placeholder packages for future features.

## Execution Flow

An interface validates a request and calls an application use case. The use case invokes domain capabilities and, when required, an integration adapter. Safety checks remain in code and cannot be delegated to a skill or agent.

## Extensibility

Add capabilities to this project and expose them through application use cases. CLI and future MCP interfaces should call those same use cases. No dynamic plugin registry is needed until a concrete use case requires one.

## Current State and Limits

Implemented: layered configuration loading, structured logging, environment diagnostics, generic project/timeline/media snapshot contracts, CapCut project discovery and reading for one observed schema, FFprobe media inspection, FFmpeg silence detection and mapping, generic timeline cut planning, a unified `remove-silence` application workflow, and a local MCP STDIO interface. The MCP exposes `list_projects`, `inspect_project`, `get_capabilities`, `analyze_silence`, `remove_silence`, and `remove_intervals`; it delegates to application use cases and the guarded CapCut adapter. The unified workflow inspects the selected project once, probes and detects silence once, maps source intervals to the timeline, plans frame-safe cuts, and passes the existing media probe to the guarded writer to avoid repeating the complete media/frame scan. Cut intervals use original timeline microseconds and are rounded inward to full frames. The CapCut offline writer reconstructs kept segments, applies Ripple Delete, updates the mirrored timeline JSON and duration metadata, checks project and media identity, and validates its output. Before writing it backs up and verifies only the three project files it changes. A transaction journal supports basic rollback after partial failure and refuses to overwrite unexpected external changes. General CapCut UI validation of the product writer remains pending; write compatibility remains `NOT_VERIFIED`. The user confirmed manual validation of TASK-005 but did not provide its exact build/schema scope. Source media is not modified and no LLM is used for timeline calculations.

## Planned Capabilities

Speech transcription and analysis, segment operations, timeline rearrangement, captions, effects, transitions, framing and zoom, multitrack editing, and export.
