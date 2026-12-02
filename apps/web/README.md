# Concordia local web UI

This is a bounded, dependency-free static SPA for the scientist-facing local workflow. It calls the canonical `/api/v1` endpoints and does not compute scientific results in the browser.

Serve `apps/web` from a static server and proxy `/api/v1` to the Concordia API. For a different local API origin, set `window.CONCORDIA_API_BASE` before loading `index.html`. The UI expects the version-1 routes in `Concordia_Design/architecture/API_CONTRACTS.md`: project creation, multipart dataset intake, quality, acknowledgement, analysis-plan preview/approval, run polling, results, findings, and Markdown report export.

The upload form is intentionally CSV-only for this bounded slice. Server-side validation remains authoritative; the interface never treats a warning acknowledgement as eligibility and never infers targets, units, or scientific conclusions.
