# Architecture

## Purpose

AI Video Editor is a single local-first engine for reusable video editing automation. Its capabilities will expand over time; silence removal is only a candidate for the first functional editing feature.

## Responsibilities

- **AI agent:** interpret intent, choose skills and capabilities, set parameters, and coordinate operations.
- **Skills:** document editing strategies and combine capabilities; they do not reimplement deterministic engine operations.
- **Engine:** validate inputs, analyze and process media, manage project/timeline operations, enforce safety, and return structured results. The engine works without an LLM.
- **Adapters:** communicate with CapCut or future editors while keeping editor-specific formats outside core logic.

## Module Boundaries

`core/` owns configuration, shared types, and errors. `application/` orchestrates use cases. `audio/` contains editor-independent FFprobe and FFmpeg processing. `integrations/` contains external adapters such as the read-only CapCut project reader. `services/` holds cross-cutting functions. `cli/` is only an interface.

Modules are added as concrete capabilities enter scope; the repository currently includes the project reader and audio inspection components, without placeholder packages for future features. Tests are grouped by unit, integration, contract, and end-to-end scope.

## Execution Flow

An interface validates a request and calls an application use case. The use case invokes domain capabilities and, when required, an integration adapter. Safety checks remain in code and cannot be delegated to a skill or agent.

## Extensibility

Add capabilities to this project and expose them through application use cases. CLI and future MCP interfaces should call those same use cases. No dynamic plugin registry is needed until a concrete use case requires one.

## Current State and Limits

Implemented: layered configuration loading, structured logging, environment diagnostics, generic project/timeline/media snapshot contracts, and a read-only CapCut Desktop adapter for one locally observed schema. Project listing, exact selection, mirrored JSON inspection, normalization, deterministic fingerprinting, and capability reporting are available through application use cases and CLI commands. TASK-003 adds reusable FFprobe media inspection, FFmpeg silence detection, and mapping from source-time intervals to supported 1x timeline segments. These operations do not modify media or projects and do not use an LLM. Production project writing and timeline mutation are not implemented. A separate one-off offline cut POC succeeded on a duplicate in CapCut 9.9.0.4252; it does not establish production write compatibility. Live editing remains `NOT_VERIFIED`.

## Planned Capabilities

Speech transcription and analysis, segment operations, timeline rearrangement, captions, effects, transitions, framing and zoom, multitrack editing, and export.
