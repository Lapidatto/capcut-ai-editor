# Agent Instructions

## Project Purpose

AI Video Editor is an extensible video editing automation engine, not a dedicated silence remover.

## Architecture

- Keep business logic independent of the CLI and any LLM.
- Separate technical capabilities from editing skills.
- Isolate external integrations in adapters.
- Reuse working components and avoid premature abstractions.
- Keep this as one evolving software project.

## Scope

- Work only on the requested activity; do not implement future features early.
- Avoid unnecessary dependencies and document consequential decisions.
- Treat the original `PROJECT_SPECIFICATION.md` as authoritative when supplied. Apply its safety rules alongside this file.

## Safety

- Never alter original media or production CapCut projects during development or diagnostics.
- Never write unknown project formats.
- Direct file writes to a project while CapCut is open are prohibited.
- Future editing through a verified live integration may be considered only through its validated adapter; no live integration is currently validated.
- A detected or user-reported CapCut version does not prove compatibility. Keep integration status `NOT_VERIFIED` until validated for that version and adapter.
- Use only a disposable project for format inspection or integration experiments, and preserve a verifiable backup before any authorized experiment.
- Never terminate user processes, hide failures, or invent external APIs.
- Never run destructive Git operations or claim validation without evidence.
- Keep processing local unless the user explicitly requests otherwise.

## Quality

- Use explicit types and validate external inputs.
- Add tests with implemented functionality and run relevant quality checks.
- Keep documentation aligned with actual behavior.

## External Integrations

- Consult current primary documentation when available.
- Validate against the installed version; document unverified assumptions.
- Keep integration code isolated.

## Completion Report

Report created and modified files, implemented behavior, decisions, commands, test and quality results, limitations, blockers, and recommended next work.


## Development Philosophy

The primary objective of this project is to deliver
functional video editing capabilities.

Prioritize working end-to-end functionality over
unnecessary architectural complexity.

### 2. Testing Policy

The user is responsible for validating implemented
functionality.

By default, the coding agent must NOT:

- Create automated tests.
- Update automated tests.
- Execute automated tests.
- Execute unit test suites.
- Execute integration test suites.
- Execute end-to-end test suites.
- Execute regression test suites.
- Generate coverage reports.
- Pursue coverage targets.
- Execute repetitive validation commands.
- Perform graphical interface testing.

Existing automated tests may remain in the
repository.

Automated tests shall only be created, modified
or executed when explicitly requested by the user.

Do not automatically execute:

- pytest
- pytest-cov
- Ruff
- Mypy
- Other development quality tools

These activities require an explicit request.

Runtime input validation, compatibility checks,
error handling and integrity safeguards remain
part of the software implementation.

Runtime safeguards are not automated tests.
### Runtime Policy

- Keep runtime execution simple and efficient.
- Execute deterministic operations locally.
- Do not require an LLM for media processing,
  silence detection or timeline manipulation.
- Return compact, structured execution results.
- Avoid unnecessary AI calls.
- Do not load development documentation or tests
  during normal tool execution.

### Error Handling

- Report errors using clear messages and error codes.
- Maintain local operational logs.
- Provide actionable information when an
  operation fails.
- Do not expose unnecessary implementation details
  to end users.
- Never report success when an operation failed.

### Safety Policy

- Preserve original media files.
- Create a minimal project-state backup before
  modifying an existing project.
- Provide basic recovery when an editing
  operation fails.
- Do not implement advanced backup management
  until a real requirement exists.
- Never write unsupported project formats.
- Never modify open CapCut project files directly.

### Architecture Policy

- Maintain a single extensible video editing engine.
- Implement reusable technical capabilities.
- Keep skills separate from execution logic.
- Avoid premature abstractions.
- Add infrastructure only when required by
  implemented functionality.
- Prioritize the simplest reliable implementation.

### Delivery Priority

1. Functional behavior.
2. Essential safety.
3. Correct error handling.
4. Maintainability.
5. Performance.
6. Additional infrastructure when necessary.
