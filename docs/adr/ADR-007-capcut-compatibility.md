# ADR-007 — CapCut Compatibility State

- Date: 2026-11-29
- Status: PROPOSED

## Context

Community integrations manipulate project files whose schema is undocumented and version-sensitive. The user reports CapCut Desktop 9.9.0; the installed application path indicates 9.9.0.4252. A local offline POC succeeded on one simple CapCut-generated duplicate, but that does not establish a reusable production adapter. The official CapCut × Codex connected workflow does not establish a local Python API.

## Problem

Determine whether production project mutation can be enabled.

## Alternatives

Validated live integration; offline-only file integration; unsupported integration; remain unverified pending evidence.

## Decision

Keep product adapter compatibility `NOT_VERIFIED`; diagnostics remain read-only. Record the experimental offline procedure as `OFFLINE_ONLY` for the one tested simple draft on the 9.9.0.4252 application path. Do not enable production writes until the adapter's schema validation, backup/restore, recovery, and broader feature limits are implemented and tested. The official connected workflow may be evaluated separately if its account, cloud, and local-persistence behavior matches project requirements. This ADR remains proposed.

## Rationale and Consequences

The POC removed source interval 5–8 seconds from a disposable copy, saved the copy in CapCut, and verified reopening. SHA-256 checks preserved the original project and media. No production writes are allowed. Restoration from the pristine duplicate baseline was not run because the altered copy is being retained for review; the original project remains unchanged.

## Evidence

See [the CapCut research spike](../research/capcut-integration-spike.md) and [environment inspection](../research/environment-inspection.md).
