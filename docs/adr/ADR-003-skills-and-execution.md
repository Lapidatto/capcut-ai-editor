# ADR-003 — Separate Skills from Execution

- Date: 2026-11-29
- Status: ACCEPTED

## Context

Agent instructions may guide editing decisions, but must not be the authority for deterministic behavior or safety.

## Problem

Prevent duplicated implementations and keep the engine usable without an LLM.

## Alternatives

Put editing code inside each skill; make the engine agent-dependent; keep strategies in skills and operations in the engine.

## Decision

Skills document strategies and consume engine capabilities; validation, operations, and safety remain in the engine.

## Rationale and Consequences

This permits non-AI callers and multiple skills to reuse the same verified operations. Skill creation is outside TASK-001.

## Evidence

TASK-001 defines these responsibilities and explicitly excludes skill implementation.
