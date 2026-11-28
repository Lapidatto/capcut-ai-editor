# ADR-002 — Capability-Oriented Architecture

- Date: 2026-11-29
- Status: ACCEPTED

## Context

The engine is intended to grow beyond a first editing feature and provide operations to multiple interfaces and agents.

## Problem

Keep new editing functions reusable without creating one application per feature.

## Alternatives

Separate application per editing function; feature-specific monolith; shared engine organized around technical capabilities.

## Decision

Maintain one project and organize reusable operations as capabilities, with application use cases orchestrating them.

## Rationale and Consequences

Skills can describe strategy while deterministic code owns execution and safety. Avoid a dynamic plugin framework until a concrete need exists.

## Evidence

The modular scope and agent/skill/engine separation are specified by TASK-001.
