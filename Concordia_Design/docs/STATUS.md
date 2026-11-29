# Concordia implementation status

## Current state

- Scope reconciliation completed on 2026-11-29.
- ADR-0001 records the approved multi-omics and ML direction.
- Phase 0 completed previously; Phase 1 intake is now implemented and audited on 2026-11-29. Phases 2–7 are not advanced by this change.
- Existing Concordia, BioLab MCP, GlucoPulse, and CellForge repositories are not used or modified.

## Scope decision

Concordia is a CPU-first observational multi-omics cohort analysis product for permitted derived feature tables. Its ML hypothesis is modality-adaptive gated fusion with explicit missingness masks and calibrated predictive uncertainty. It is not a causal, clinical-decision, pathogen, sequence-design, or unrestricted biological execution system.

## Implemented local product

- Phase 1: authenticated project creation, durable safe CSV/Parquet intake, declared modality specs, explicit availability and missingness masks, source/license metadata, original/normalized provenance hashes, missingness quality ledger, target-leakage guard, and restart-safe normalized artifacts.
- Phase 2: not audited or advanced in this Phase 1 change.
- Phase 3: not audited or advanced in this Phase 1 change.
- Phase 4: not audited or advanced in this Phase 1 change.
- Phase 5: not advanced; Phase 1 upload/project boundary was corrected in the existing static workflow.
- Phase 6: not audited or advanced in this Phase 1 change.
- Phase 7: not audited or advanced in this Phase 1 change.

## Phase 1 acceptance audit

| Criterion | Status | Evidence |
|---|---|---|
| Project intake records purpose, owner, data category, policy, and storage profile | Implemented | `Project`, `ConcordiaWorkflow.create_project`, `POST /api/v1/projects`; `test_phase1_persistence.py` |
| Safe local file intake with bounded CSV/Parquet parsing and signature/content checks | Implemented | `ConcordiaWorkflow.register_dataset`; malformed, NUL, path, MIME, Parquet signature, and size tests in `test_phase1_intake.py` |
| Supported modality contracts and explicit missingness | Implemented | `ModalitySpec`, modality column validation, `availability` and `missingness_mask`; valid/missingness test |
| Cohort/sample normalization, duplicate rejection, numeric validation, and target-leakage guard | Implemented | `workflow.py`; duplicate, malformed, zero-row, finite numeric, and leakage tests |
| Provenance and immutable normalized artifact references | Implemented | original/normalized SHA-256 manifest fields, `FilesystemArtifactStore`, `SQLiteIngestionRepository`; persistence and tamper tests |
| Quality ledger and acknowledgement boundary | Implemented | `QualityReport`, missingness/few-cohort warnings, acknowledgement endpoint; `test_e2e_workflow.py` |
| Restart behavior for Phase 1 state | Implemented | SQLite ingestion repository reload and fail-closed artifact verification in `test_phase1_persistence.py` |
| API/SDK/UI intake boundary | Implemented | authenticated API multipart contract, SDK upload path, corrected static UI project/dataset requests; API and end-to-end tests |
| Full Phase 1 verification | Tested | `uv run pytest` (see commit evidence); lint/type/security checks below |

### Phase 1 limitations

- Authentication remains the documented local single-user token boundary; hosted RBAC and project membership are later work.
- Rejected inputs are fail-closed and never published; a durable quarantine ledger is not part of this phase’s accepted contract.
- Analysis plans and run records remain in-memory because persisting Phase 2 execution is explicitly out of scope here.
- `uv sync`: passed after adding the bounded `polars` Parquet reader; lockfile updated.
- `uv run pytest`: 21 passed, 3 expected dependency deprecation warnings.
- `uv run ruff check packages services tests`: passed.
- `uv run mypy packages services`: passed with no issues in 16 source files.
- `uv run pip-audit --strict`: passed with no known vulnerabilities.
- `uv run alembic upgrade head` and `uv run alembic current`: passed; head `0002_ingestion_records`.
- `docker build --tag concordia:full-local .`: passed on the local CPU container runtime.
- Final live smoke test: `/` served the scientist SPA, `/health/live` returned 200, and authenticated `/api/v1/capabilities` returned the registered operation; server was stopped afterward.
- `uv run python scripts/run_synthetic_demo.py`: passed; one measured run completed in 7.5 ms on the development machine, with 2 held-out test rows. The proposed model did not improve over the majority baseline in this tiny fixture; no improvement claim is made.
- Live local API smoke test: `/health/live`, `/health/ready`, and `/api/v1/capabilities` returned 200 responses; server stopped after verification.
- Synthetic fixture: `tests/fixtures/synthetic_multiomics.json`; explicitly labeled synthetic and not a scientific result.
- Warnings: FastAPI `on_event` and Starlette/httpx test-client deprecation warnings; no failing checks. Replace the startup hook with lifespan before dependency upgrades make this mandatory.
- No public deployment, private dataset access, paid API, raw sequence processing, pathogen processing, causal inference, or external LLM call was performed.

## Next ticket

P2-01 — analysis plan and CPU baseline execution, after owner review of the Phase 1 acceptance evidence.
