# Concordia implementation status

## Current state

- Scope reconciliation completed on 2026-11-29; Phase 7 package work is recorded on `feat/phase-7-research-release`.
- ADR-0001 records the approved multi-omics and ML direction.
- Phase 0 completed previously; Phases 1 and 2 are implemented and audited. Phase 3 credibility checks and the frozen evaluation harness are implemented and audited on 2026-11-29. Phase 4 evidence/report/retrieval work is implemented. Phase 5 is merged in `1d11e5b`; Phase 6 is implemented in `abcd4c1` and `4d5d8c7` with PR #2 open and not merged; Phase 7 is isolated from `4d5d8c7`.
- Existing Concordia, BioLab MCP, GlucoPulse, and CellForge repositories are not used or modified.

## Scope decision

Concordia is a CPU-first observational multi-omics cohort analysis product for permitted derived feature tables. Its ML hypothesis is modality-adaptive gated fusion with explicit missingness masks and calibrated predictive uncertainty. It is not a causal, clinical-decision, pathogen, sequence-design, or unrestricted biological execution system.

## Implemented local product

- Phase 1: authenticated project creation, durable safe CSV/Parquet intake, declared modality specs, explicit availability and missingness masks, source/license metadata, original/normalized provenance hashes, missingness quality ledger, target-leakage guard, and restart-safe normalized artifacts.
- Phase 2: implemented and audited on 2026-11-29.
- Phase 3: implemented and audited on 2026-11-29. Versioned checks gate publication and the operator-only evaluation endpoint uses frozen development and held-out synthetic fixtures.
- Phase 4: implemented and audited on 2026-12-02; optional external model execution remains disabled by design.
- Phase 5: implemented and merged in `1d11e5b`; the React/Vite scientist workbench uses the canonical API and generated OpenAPI client schema.
- Phase 6: implemented on `feat/phase-6-integration`; final verification evidence is recorded below. GitHub reported no checks for the branch, so CI is not claimed.
- Phase 7: frozen synthetic research package and release documentation are implemented below. Real biological validation remains incomplete.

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

## Phase 3 acceptance audit

| Criterion | Status | Evidence |
|---|---|---|
| Versioned, independently interpretable credibility findings | Implemented | `packages/core/src/concordia_core/credibility.py`; `Finding` contract; `tests/test_phase3_credibility.py` |
| Missingness disclosure and acknowledged-warning preservation | Implemented | `CRED-MISSINGNESS-DISCLOSURE`; acknowledged missingness remains `warning`; blocked findings never become passes |
| Cohort/unit consistency and invalid split/leakage checks | Implemented | `CRED-COHORT-UNIT-CONSISTENCY`, `CRED-SPLIT-LEAKAGE`; seeded held-out faults |
| Insufficient metadata and unsupported conclusion checks | Implemented | `CRED-METADATA-COMPLETENESS`, `CRED-UNSUPPORTED-CONCLUSION`; seeded development/held-out faults |
| Denominator/result mismatch and input/version/hash checks | Implemented | `CRED-DENOMINATOR-MATCH`, `CRED-INPUT-VERSION`, `CRED-RESULT-HASH`; tamper and wrong-hash tests |
| Reproducibility completeness and unavailable-rule refusal | Implemented | `CRED-REPRODUCIBILITY`, rule-availability gate, restart and incomplete-manifest tests |
| Fail-closed publication and suppressed-data behavior | Implemented | blocked runs expose empty results/no evidence and retain non-sensitive finding reasons only |
| Documented findings and evaluation API | Implemented | `GET /api/v1/runs/{id}/findings`, `POST /api/v1/evaluations`; operator-role authorization and response-contract test |
| Frozen development/regression and held-out protocol | Implemented | `Concordia_Design/evaluation/phase3-protocol.json`; separate fixture manifests under `tests/fixtures/phase3/` |
| Detection evaluation versus deterministic checklist baseline | Measured | Development: 6 cases, 5 blocking, precision 1.0, recall 1.0, 0 false positives, 0 missed; held-out: 4 cases, 3 blocking, precision 1.0, recall 1.0, 0 false positives, 0 missed. Baseline detected 5/5 development faults and 0/3 held-out faults. |
| Evaluation runtime and memory | Measured | `run_frozen_evaluation`: development 0.344 ms / 43,008 KB; held-out 0.142 ms / 43,072 KB on the local Python 3.13 CPU environment; measurements are machine-specific |

### Phase 3 reproduction commands

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv run pytest -q tests/test_phase3_credibility.py
uv run python -c 'from concordia_core import run_frozen_evaluation; import json; print(json.dumps({k: run_frozen_evaluation(k) for k in ("development", "held_out")}, indent=2, sort_keys=True))'
uv run ruff check packages services tests scripts
uv run mypy packages services
uv run alembic upgrade head
uv run alembic current
uv run pip-audit --strict
docker build --tag concordia:phase3-local .
```

### Phase 3 limitations and unproven claims

- The evaluation cases are frozen synthetic fault fixtures, not biological validation or evidence of population performance.
- The deterministic checklist baseline is intentionally simple and was not tuned on held-out cases; its zero held-out detections are reported as a failure, not hidden.
- Rule findings establish consistency and provenance gates over the artifacts they inspect; they do not establish causality, clinical utility, or scientific novelty.
- Hosted RBAC, signed artifact attestations, distributed jobs, and later evidence/LLM or frontend phases remain out of scope.

## Phase 4 acceptance audit

| Criterion | Implementation location | Test evidence | Status |
|---|---|---|---|
| Immutable verified bundle for published runs | `packages/core/src/concordia_core/evidence.py`, `workflow.py`, `FilesystemArtifactStore` | `tests/test_phase4_evidence.py`; published-only gate, canonical digest, artifact hash checks, immutable overwrite test | Implemented |
| Required provenance, plan, method, missingness, calibration, findings, limitations, and permitted results | `build_evidence_payload`, `EvidenceBundle` | `test_evidence_report_artifacts_search_and_explanation_contract` and existing Phase 2/3 tests | Implemented |
| Deterministic offline Markdown and HTML reports | `evidence.py` templates and report API | report format/content assertions and full suite | Implemented |
| SQLite FTS5 read-only retrieval over permitted evidence | migration `0003_evidence_fts.py`, storage repository, `/api/v1/evidence/search` | search/auth assertions in Phase 4 tests | Implemented |
| Authorized, hash-verified artifact export | `workflow.get_verified_artifact`, `/api/v1/artifacts/{artifact_id}` | artifact API and tamper tests | Implemented |
| Standalone bundle verification | `scripts/verify_evidence_bundle.py` | direct verifier test and documented command | Implemented |
| Grounded explanation contract and fail-closed fallback | `packages/core/src/concordia_core/explanations.py` | fabricated citation, unsupported language, prompt-injection, and API fallback tests | Implemented; deterministic adapter only |
| Restart and corruption behavior | durable run reload and verification on read | existing persistence tests plus Phase 4 tamper coverage | Implemented |
| Phase 4 checks and documentation | README, API/backend/workflow docs, migration | 45 passed; Ruff and mypy clean; Alembic head `0003_evidence_fts`; pip-audit no known vulnerabilities; Docker image build passed | Implemented |

### Phase 4 reproduction commands

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv run pytest -q
uv run ruff check packages services tests scripts
uv run mypy packages services
uv run alembic upgrade head
uv run alembic current
uv run pip-audit --strict
docker build --tag concordia:phase4-local .
```

The evidence verifier accepts a bundle artifact and the managed artifact directory:

```bash
uv run python scripts/verify_evidence_bundle.py .concordia/artifacts/<bundle-artifact-id>.bin --artifact-root .concordia/artifacts
```

Reports contain computed summaries only. Synthetic fixtures are not biological validation, and this phase establishes neither causation nor clinical utility. The optional language boundary is disabled; the deterministic report is the required fallback. The installed ECC trash-guard hook remains unavailable because its `ModuleNotFoundError` packaging defect causes a fail-open warning; a manual review of changed code, artifact path handling, suppression behavior, and tests was performed instead.

## Next ticket

P7-01 — release and research package after owner review of Phase 6 evidence.

## Phase 7 research-release audit

### Baseline and dataset decision

Phase 7 starts from Phase 6 tip `4d5d8c7eeebcc74ecd4cdd29a3c723e424199e4f` because Phase 6 PR #2 is not merged into `main`. The Phase 6 feature branch was pushed without rewriting history; Phase 7 PR #3 has passing recorded Python checks. The `research/real-data-validation` branch admits a local-only CLL IGHV benchmark from pinned processed packages; no raw data are committed or redistributed.

### Frozen protocol and measured synthetic package

| Requirement | Evidence | Status | Limitation |
|---|---|---|---|
| Versioned research protocol | `Concordia_Design/evaluation/phase7-protocol.json`; SHA-256 `a690c898633cbf38466f5d2d55bc52c1e57c4774dd2e94a053ac0838f3662cf7` | PASS | Synthetic protocol only |
| Reproducible preprocessing/evaluation command | `scripts/run_phase7_evaluation.py` | PASS | Uses six-row fixture and backend method harness |
| Public real-data evaluation | `cll-admission-manifest.json`, retrieval script, CLL report, versioned JSON result | PASS with local-only restriction | No raw EGA data; package/data redistribution rights require separate review |
| Missing-modality experiments | 60 records, five seeds, four conditions in `phase7-synthetic.json` | PASS | Descriptive, two test rows per seed |
| Calibration and uncertainty fields | Backend Brier/ECE, probabilities, masks, denominators | PARTIAL | No inferential intervals justified at n=6 |
| Artifact/provenance preservation | Versioned result hashes and existing evidence verifier | PASS | Timing/RSS are machine-specific |
| Cross-client Phase 6 contracts | Phase 6 SDK/CLI/MCP tests and in-process integration | PASS | Hosted MCP and live cross-process loopback remain unverified |
| Browser E2E and axe checks | `npm run test:e2e`: 4 passed (desktop and mobile Chromium) against isolated Uvicorn/Vite servers | PASS locally | CI workflow added; hosted CI result pending |
| Independent CLL audit | `CLL_INDEPENDENT_AUDIT.md`, `cll-independent-audit.json`, five integrity/leakage tests | PASS with methodological limits | Same evaluator was rerun; no independent estimator reimplementation |
| Release licensing | Repository inspection | PARTIAL | No repository license file; third-party data rights not inferred |

### Release decision

Software engineering readiness is **PASS locally / CI pending**: prior Phase 1–6 checks pass on their recorded commits, Phase 7 adds a reproducible real-data package, and the browser/axe suite passes locally. The independent audit confirms numeric reproducibility and fold-local preprocessing, but classifies interval coverage and independent estimator replication as partial/not verified. Scientific validation readiness is **PARTIAL**: the CLL result is cohort-specific and does not establish biological generalization or superiority. A stable `v1.0.0` release is not justified; a prerelease research package remains more accurate.

## Phase 6 integration audit and acceptance

### Baseline audit

At the Phase 6 branch start, the API already owned all scientific state transitions, credibility gates, and evidence verification. The SDK had only capabilities, project creation/listing, upload, quality, acknowledgement, plan creation/approval, run start, and Markdown report methods with untyped `Any` responses and no exception taxonomy. The CLI exposed four flat commands. The MCP server exposed four direct `httpx` read tools and had no bounded collection, quality, result, manifest, evidence, or search tools. Existing MCP registration coverage asserted only tool names.

### Implemented

- Typed SDK transport with context-manager cleanup, bounded timeouts, GET-only retries, stable exception classes, typed contract parsing, safe idempotency-key run starts, report/artifact export, and evidence retrieval.
- Canonical API collection/read routes for project datasets, project runs, and analysis-plan retrieval.
- Hierarchical CLI commands for projects, datasets, plans, runs, evidence export, and offline bundle verification; JSON output and explicit mutation confirmation are supported.
- Read-only MCP tools for capabilities, projects, datasets, quality, runs, results, findings, manifests, evidence summaries, bounded search, and deterministic report summaries.
- Cross-client contract tests for authentication errors, mutation retry behavior, collection authorization, CLI discovery, and MCP tool registration.
- README, usage, API contract, security, phase, and status documentation updated without changing the scientific scope.

### Verification record

- `UV_CACHE_DIR="$PWD/.uv-cache" uv sync --locked`: passed.
- `uv run pytest -q`: 49 passed, 3 existing FastAPI/Starlette deprecation warnings.
- `uv run ruff check packages services tests scripts`: passed.
- `uv run mypy packages services`: passed with no issues in 21 source files.
- `git diff --check`: passed.
- `uv run alembic upgrade head && uv run alembic current`: passed; `0003_evidence_fts (head)`.
- `uv run pip-audit --strict`: passed; no known vulnerabilities. The first sandboxed attempt was DNS-blocked and was rerun with network permission.
- `docker build --tag concordia:phase6-local .`: passed on the local CPU container runtime.
- `cd apps/web && npm ci && npm test -- --run && npm run build`: passed; 2 frontend tests and production build passed. Existing jsdom canvas and Rollup bundle-size warnings remain non-failing.
- `uv run python -m concordia_cli.main --help`: passed and displayed the hierarchical Phase 6 command tree.
- `uv run python -m concordia_cli.main evidence verify /private/tmp/concordia-phase6-inprocess-bundle-2.json --json`: passed; 3 artifacts verified.
- MCP stdio protocol harness: initialized successfully with protocol `2025-11-25`, discovered 12 read-only tools.
- `CONCORDIA_INPROCESS=1 CONCORDIA_DATA_ROOT=/private/tmp/concordia-phase6-inprocess-2 CONCORDIA_PHASE6_OUTPUT=/private/tmp/concordia-phase6-inprocess-bundle-2.json uv run python scripts/run_phase6_integration.py`: passed against the real FastAPI application. One warning, published run, 2 SDK result rows, 2 MCP result rows, 3 SDK findings, 3 MCP findings, 2,071-character report, and independent bundle verification `verified: true` over 3 artifacts.
- A separate live Uvicorn/HTTPX replay was attempted, but this execution environment terminated or isolated loopback server processes after health probing. No live-network success is claimed; the recorded cross-client replay uses FastAPI TestClient against the actual routes and schemas.

Hosted Claude, ChatGPT, and remote MCP connections remain unverified and are not advertised as supported integrations.
