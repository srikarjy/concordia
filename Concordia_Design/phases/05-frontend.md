# Phase 5 — Scientist-facing workbench

**Entry:** ingestion, results, findings and bundle contracts available. **Exit:** complete guided local workflow usable without coding.

1. Build routes: workspace, project catalog, dataset import/quality, plan review, run progress, results, credibility panel, evidence explorer and export.
2. Generate typed client from OpenAPI; TanStack Query for server state, React Hook Form plus Zod for client feedback (server still validates).
3. Render missingness and quality charts, aggregate comparisons with uncertainty, evidence provenance and warning cards; provide tabular equivalents, units, denominator and accessible descriptions.
4. Human approval screen presents exact plan, warnings, resource estimate and immutable plan hash. No hidden auto-run. Display status transitions with bounded polling, cancel button, retry only appropriate failures.
5. Export HTML/Markdown/JSON bundle with manifest; download authorization checked server-side. Optional explanation pane cannot change scientific values.

**Stack:** React, TypeScript, Vite, Tailwind, accessible Radix primitives, TanStack Query, Vega-Lite via react-vega, Playwright/Vitest/axe-core. Browser → `/api/v1` over HTTPS production; same-origin reverse proxy / loopback Vite dev proxy. `GET /runs/{id}` polling, optional SSE status later.

**Security:** server owns auth and scopes; strict CSP, no rendering user HTML, escaping/sanitization, CSRF protection for cookie sessions, no PII in browser analytics or shared links. A warning cannot be dismissed into a pass; acknowledgement is distinct from status. Test keyboard use, screen reader labels, loading, blocked, empty, cancellation and failed states.

**Handoff:** Phase 6 and release share canonical API; no business logic or statistical calculation in frontend. See FRONTEND and VISUALIZATION specifications.
