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
