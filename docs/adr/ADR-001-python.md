# ADR-001 — Python as the Primary Language

- Date: 2026-11-29
- Status: ACCEPTED

## Context

The project targets a local Windows automation engine with media tooling and a CLI. TASK-001 selects Python 3.12.

## Problem

Choose a language for the first implementation and its reusable capabilities.

## Alternatives

Python, .NET, and JavaScript/TypeScript.

## Decision

Use Python 3.12 as the primary language and `uv` for reproducible dependency management.

## Rationale and Consequences

Python supports local process and media workflows and aligns with the requested stack. Host Python 3.10 is below the target, so execution requires a compatible interpreter.

## Evidence

This decision follows the explicit TASK-001 stack. No performance benchmark was required for the bootstrap.
