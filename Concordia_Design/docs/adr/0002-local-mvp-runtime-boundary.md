# ADR-0002: Local MVP runtime boundary

**Date**: 2026-11-29  
**Status**: accepted  
**Deciders**: project owner directive for local CPU delivery

## Context

The complete synthetic journey must be usable without a hosted database, GPU, paid API, or external model. The Phase 0 repository already provides SQLite and managed artifact primitives, but the first end-to-end implementation must remain small enough to verify locally.

## Decision

The local reference workflow uses an in-process service store, a synchronous bounded CPU worker path, a static accessible web client, an authenticated loopback REST API, an SDK/CLI, and an official MCP FastMCP read-only facade. Numeric results and reports are deterministic and template-generated. SQLite and filesystem adapters remain the persistence seam for the next hardening pass.

## Consequences

- The full synthetic workflow is easy to run and test on a laptop.
- The current process restart loses workflow records; this is an explicit local-MVP limitation, not a persistence guarantee.
- Hosted multi-user authorization, durable job leases, browser build packaging, and remote MCP authentication remain release-hardening work.
- No external LLM or private dataset is required to demonstrate scientific behavior.
