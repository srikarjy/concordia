# Concordia implementation status

## Current state

- Scope reconciliation completed on 2026-11-29.
- ADR-0001 records the approved multi-omics and ML direction.
- Phases 0–7 local implementation completed on 2026-11-29; hosted hardening is not claimed.
- Existing Concordia, BioLab MCP, GlucoPulse, and CellForge repositories are not used or modified.

## Scope decision

Concordia is a CPU-first observational multi-omics cohort analysis product for permitted derived feature tables. Its ML hypothesis is modality-adaptive gated fusion with explicit missingness masks and calibrated predictive uncertainty. It is not a causal, clinical-decision, pathogen, sequence-design, or unrestricted biological execution system.

## Implemented local product

- Phase 1: authenticated project creation, safe CSV intake, declared modality specs, explicit availability masks, source/license metadata, missingness quality ledger, and leakage-safe cohort split prerequisites.
- Phase 2: CPU majority baseline and modality-adaptive gated linear model, deterministic seed, train/calibration/test cohort manifest, held-out metrics, missing-modality stress evaluation, calibration error, Brier score, and abstention rate.
- Phase 3: machine-readable findings, limitations, artifact digests, immutable plan hash, deterministic run records, and token-protected object access.
- Phase 4: deterministic evidence bundle/report and explanation adapter with no model-generated numerics; provider boundary is ready for a future verified adapter.
- Phase 5: accessible static scientist workflow at `/` for project creation, upload, quality acknowledgement, plan approval, run, result review, and Markdown export.
- Phase 6: Python REST SDK, Typer CLI, and read-only official FastMCP tools for projects, run status, findings, and reports.
- Phase 7: root README, synthetic demo script, Docker build, CI, lockfile, dependency audit, and reproducibility tests.
- `uv sync --locked`: passed.
- `uv run pytest`: 10 passed.
- `uv run ruff check packages services tests`: passed.
- `uv run mypy packages services`: passed.
- `uv run pip-audit --strict`: passed with no known vulnerabilities after upgrading pytest to 9.2.0.
- `uv run alembic upgrade head` and `uv run alembic current`: passed; head `0001_foundation`.
- `docker build --tag concordia:full-local .`: passed on the local CPU container runtime.
- Final live smoke test: `/` served the scientist SPA, `/health/live` returned 200, and authenticated `/api/v1/capabilities` returned the registered operation; server was stopped afterward.
- `uv run python scripts/run_synthetic_demo.py`: passed; one measured run completed in 7.5 ms on the development machine, with 2 held-out test rows. The proposed model did not improve over the majority baseline in this tiny fixture; no improvement claim is made.
- Live local API smoke test: `/health/live`, `/health/ready`, and `/api/v1/capabilities` returned 200 responses; server stopped after verification.
- Synthetic fixture: `tests/fixtures/synthetic_multiomics.json`; explicitly labeled synthetic and not a scientific result.
- Warnings: FastAPI `on_event` and Starlette/httpx test-client deprecation warnings; no failing checks. Replace the startup hook with lifespan before dependency upgrades make this mandatory.
- No public deployment, private dataset access, paid API, raw sequence processing, pathogen processing, causal inference, or external LLM call was performed.

## Next ticket

Post-release hardening — durable SQLite-backed workflow records, full project membership/RBAC, artifact metadata authorization, and separate held-out benchmark corpus before any hosted claim.
