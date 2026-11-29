# Concordia implementation status

## Current state

- Scope reconciliation completed on 2026-11-29.
- ADR-0001 records the approved multi-omics and ML direction.
- Phase 0 implementation completed for the foundation skeleton on 2026-11-29.
- Existing Concordia, BioLab MCP, GlucoPulse, and CellForge repositories are not used or modified.

## Scope decision

Concordia is a CPU-first observational multi-omics cohort analysis product for permitted derived feature tables. Its ML hypothesis is modality-adaptive gated fusion with explicit missingness masks and calibrated predictive uncertainty. It is not a causal, clinical-decision, pathogen, sequence-design, or unrestricted biological execution system.

## Phase 0 evidence

- Implementation: repository skeleton, strict contracts, SQLite/artifact adapters, API health/capabilities, fake worker, fixture, Alembic migration, frontend shell, Makefile and CI workflow.
- `uv sync --locked`: passed.
- `uv run pytest`: 6 passed.
- `uv run ruff check packages services tests`: passed.
- `uv run mypy packages services`: passed.
- `uv run pip-audit --strict`: passed with no known vulnerabilities after upgrading pytest to 9.2.0.
- `uv run alembic upgrade head` and `uv run alembic current`: passed; head `0001_foundation`.
- `docker build --tag concordia:phase0 .`: passed on the local CPU container runtime.
- Live local API smoke test: `/health/live`, `/health/ready`, and `/api/v1/capabilities` returned 200 responses; server stopped after verification.
- Synthetic fixture: `tests/fixtures/synthetic_multiomics.json`; explicitly labeled synthetic and not a scientific result.
- Warnings: FastAPI `on_event` and Starlette/httpx test-client deprecation warnings; no failing checks. Replace the startup hook with lifespan before dependency upgrades make this mandatory.
- No Phase 1+ analysis, ingestion, ML training, deployment, publishing, or external model integration was started.

## Next ticket

P1-01 — project and multi-omics dataset intake contracts, after owner review of the Phase 0 evidence.
