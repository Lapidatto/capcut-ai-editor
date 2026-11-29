# Architecture

## Purpose

AI Video Editor is a single local-first engine for reusable video editing automation. Its capabilities will expand over time; silence removal is only a candidate for the first functional editing feature.

## Responsibilities

- **AI agent:** interpret intent, choose skills and capabilities, set parameters, and coordinate operations.
- **Skills:** document editing strategies and combine capabilities; they do not reimplement deterministic engine operations.
- **Engine:** validate inputs, analyze and process media, manage project/timeline operations, enforce safety, and return structured results. The engine works without an LLM.
- **Adapters:** communicate with CapCut or future editors while keeping editor-specific formats outside core logic.

## Module Boundaries

`core/` owns configuration, shared types, and errors. `application/` orchestrates use cases. `capabilities/` will expose reusable operations. `audio/`, `video/`, `editing/`, and `timeline/` will hold technical domain behavior as it is implemented. `integrations/` contains external adapters. `services/` holds cross-cutting functions. `cli/` is only an interface.

Only modules required by working bootstrap features are present; planned directories are not populated with empty placeholders. Tests are grouped by unit, integration, contract, and end-to-end scope.

## Execution Flow

An interface validates a request and calls an application use case. The use case invokes domain capabilities and, when required, an integration adapter. Safety checks remain in code and cannot be delegated to a skill or agent.

## Extensibility

Add capabilities to this project and expose them through application use cases. CLI and future MCP interfaces should call those same use cases. No dynamic plugin registry is needed until a concrete use case requires one.

## Current State and Limits

Implemented: layered configuration loading, structured logging, `version`, and read-only environment diagnostics. FFmpeg and FFprobe are available for future media capabilities, but media analysis/editing is not implemented. A one-off offline cut POC succeeded on a duplicate in CapCut 9.9.0.4252. CapCut project reading/writing, timeline mutation, MCP, GUI, cloud services, and AI API integration are not implemented in the product. General product-adapter compatibility remains `NOT_VERIFIED`.

## Planned Capabilities

Audio analysis, silence detection, segment operations, timeline rearrangement, transcription, captions, effects, transitions, framing and zoom, multitrack editing, and export.
