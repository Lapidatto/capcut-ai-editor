# ADR-007 — CapCut Compatibility State

- Date: 2026-11-29
- Status: PROPOSED

## Context

Community integrations manipulate project files whose schema is undocumented and version-sensitive. CapCut was running during local inspection.

## Problem

Determine whether production project mutation can be enabled.

## Alternatives

Validated live integration; offline-only file integration; unsupported integration; remain unverified pending evidence.

## Decision

Keep compatibility `NOT_VERIFIED`; diagnostics are read-only. This ADR remains proposed because no write strategy is validated.

## Rationale and Consequences

No project was available as a disposable fixture, and the installed editor build could not be identified reliably from executable metadata. No production writes are allowed.

## Evidence

See [the CapCut research spike](../research/capcut-integration-spike.md) and [environment inspection](../research/environment-inspection.md).
