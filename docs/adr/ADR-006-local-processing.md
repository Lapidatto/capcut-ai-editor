# ADR-006 — Local-First Processing

- Date: 2026-11-29
- Status: ACCEPTED

## Context

The project is intended to run locally and handle personal media and editing projects.

## Problem

Set the initial data handling boundary.

## Alternatives

Cloud processing by default; local processing by default with external services only by explicit future design.

## Decision

Keep the initial engine local-only. Do not send media or project contents to external services.

## Rationale and Consequences

This reduces unnecessary data exposure and aligns with the project brief. Any future network capability requires an explicit design decision.

## Evidence

TASK-001 specifies a local project and forbids sending private information to external services.
