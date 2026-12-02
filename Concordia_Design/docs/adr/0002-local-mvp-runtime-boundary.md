# ADR-0002: Local MVP runtime boundary

**Date**: 2026-11-29  
**Status**: accepted  
**Deciders**: project owner directive for local CPU delivery

## Context

The complete synthetic journey must be usable without a hosted database, GPU, paid API, or external model. The Phase 0 repository already provides SQLite and managed artifact primitives, but the first end-to-end implementation must remain small enough to verify locally.

## Decision

The local reference workflow uses an in-process execution service with a SQLite-backed Phase 1 ingestion repository, a synchronous bounded CPU worker path, a static accessible web client, an authenticated loopback REST API, an SDK/CLI, and an official MCP FastMCP read-only facade. Numeric results and reports are deterministic and template-generated. Project, dataset, quality, acknowledgement, and normalized-artifact records survive API process restart; analysis plans and runs remain outside Phase 1 scope.

## Consequences

- The full synthetic workflow is easy to run and test on a laptop.
- Phase 1 intake records survive local API process restart, while analysis plans/runs still use the in-process Phase 2+ execution path.
- Hosted multi-user authorization, durable job leases, browser build packaging, and remote MCP authentication remain release-hardening work.
- No external LLM or private dataset is required to demonstrate scientific behavior.
