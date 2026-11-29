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
- Phase 2: implemented and audited on 2026-11-29. Phase 3 and later remain unadvanced.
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
| Quality ledger and acknowledgement boundary | Implemented | `QualityReport`, durable `QualityAcknowledgement`, missingness/few-cohort warnings, blocked-quality refusal; `test_phase1_intake.py`, `test_phase1_persistence.py`, `test_e2e_workflow.py` |
| Restart behavior for Phase 1 state | Implemented | SQLite ingestion repository reload and fail-closed artifact verification in `test_phase1_persistence.py` |
| API/SDK/UI intake boundary | Implemented | authenticated API multipart contract, SDK upload path, corrected static UI project/dataset requests; API and end-to-end tests |
| Full Phase 1 verification | Tested | `uv run pytest` (see commit evidence); lint/type/security checks below |

### Phase 1 limitations

- Authentication remains the documented local single-user token boundary; hosted RBAC and project membership are later work.
- Rejected inputs are fail-closed and never published; a durable quarantine ledger is not part of this phase’s accepted contract.
- The original Phase 1 boundary kept analysis plans and runs in memory; ADR-0003 supersedes that boundary for Phase 2.

## Phase 2 acceptance audit

| Criterion | Status | Evidence |
|---|---|---|
| Eligible immutable dataset gates analysis | Implemented | Artifact digest recheck in `ConcordiaWorkflow.create_plan`/`execute`; blocked, acknowledgement, and hash mismatch tests in `tests/test_phase2_analysis.py` |
| Registered method menu includes ADR-0001 multi-omics adaptation and baselines | Implemented | `REGISTERED_METHODS`; capability and registry tests; `modality_adaptive_gated_linear_v1`, `complete_modality_logistic_v1`, `cohort_summary_v1` |
| Plan preview, explicit approval, and frozen plan hash | Implemented | `AnalysisPlan`, API body contracts, immutable state checks, `test_phase2_analysis.py`, `test_e2e_workflow.py` |
| Bounded deterministic CPU execution | Implemented | Spawned worker process, deadline and memory policy checks, cancellation/timeout tests |
| Missing-modality masks and traceable typed results | Implemented | `ResultRow`, prediction masks, complete-modality not-estimable path, hand-checkable summary test |
| Durable plans, runs, result artifacts, diagnostics, and run manifest | Implemented | SQLite records plus managed artifacts; restart and tamper tests in `test_phase2_analysis.py` |
| Reproducible rerun and idempotency behavior | Implemented | Seeded deterministic-output and idempotency tests |
| Runtime and memory measurement without scientific overclaim | Implemented with limitation | `scripts/run_synthetic_demo.py`; 136.594 ms and 44,320 KB on six-row synthetic fixture; proposed accuracy tied baseline and had worse Brier/ECE |
| Phase 2 verification and safety review | Tested | 34 full tests, 10 Phase 2 tests, Ruff, mypy, migrations, pip-audit, Docker build; ECC trash-guard limitation remains documented below |
- `uv sync`: passed after adding the bounded `polars` Parquet reader; lockfile updated.
- `UV_CACHE_DIR="$PWD/.uv-cache" uv run pytest -q tests/test_phase1_intake.py tests/test_phase1_persistence.py tests/test_e2e_workflow.py`: 15 passed, 3 expected dependency deprecation warnings.
- `UV_CACHE_DIR="$PWD/.uv-cache" uv run pytest -q`: 34 passed, 3 expected dependency deprecation warnings after Phase 2.
- `uv run ruff check packages services tests`: passed.
- `uv run mypy packages services`: passed with no issues in 16 source files.
- `uv run pip-audit --strict`: passed with no known vulnerabilities.
- `uv run alembic upgrade head` and `uv run alembic current`: passed; head `0002_ingestion_records`.
- `docker build --tag concordia:full-local .`: passed on the local CPU container runtime.
- Prior local live smoke evidence exists in the Phase 1 baseline commit; a fresh bind-based live smoke was attempted here but the sandbox denied loopback bind (`[Errno 1] operation not permitted`). The API-to-storage behavior is verified through the real FastAPI multipart path and reload test; no new live bind result is claimed for this run.
- Phase 2 measured fixture: `uv run python scripts/run_synthetic_demo.py` passed; six synthetic rows produced 3 train, 1 calibration, and 2 test rows, 136.594 ms runtime, and 44,320 KB peak worker memory. Proposed accuracy matched the majority baseline (0.5) while Brier/ECE were worse; no superiority claim is made.
- Live local API smoke test: `/health/live`, `/health/ready`, and `/api/v1/capabilities` returned 200 responses; server stopped after verification.
- Synthetic fixture: `tests/fixtures/synthetic_multiomics.json`; explicitly labeled synthetic and not a scientific result.
- Warnings: FastAPI `on_event` and Starlette/httpx test-client deprecation warnings; no failing checks. Replace the startup hook with lifespan before dependency upgrades make this mandatory.
- No public deployment, private dataset access, paid API, raw sequence processing, pathogen processing, causal inference, or external LLM call was performed.
- Phase 2 limitations: cancellation is cooperative at the local run boundary; distributed leases, hard-kill recovery, statistical credibility checks, and real-cohort validation remain later-phase work. The tiny synthetic fixture is not biological evidence.
- ECC trash-guard review: the installed hook is unavailable because `trash-guard.py` imports `protected_paths` from its missing `rstack/tools/` location while the module is packaged only under sibling `rstack/harness/`. Direct hook execution was manually checked with the harness path supplied, including deletion triage and body execution; the installed hook tests/source were reviewed. The host hook remains fail-open and was not changed because it is outside this repository.

## Next ticket

P3-01 — credibility checks and evaluation harness, after owner review of the Phase 2 acceptance evidence.
