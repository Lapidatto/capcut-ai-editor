# ADR-004 — Keep the CLI Outside Business Logic

- Date: 2026-11-29
- Status: ACCEPTED

## Context

The CLI is the first interface; other interfaces may follow.

## Problem

Keep future interfaces from duplicating or owning editing behavior.

## Alternatives

Implement behavior directly in commands; route commands through application use cases.

## Decision

CLI commands call application functions; business logic must not depend on Typer or Rich.

## Rationale and Consequences

The same use cases can be exposed through a future MCP server or other interface.

## Evidence

The initial doctor logic resides in `application/doctor.py`, separate from the Typer entry point.
