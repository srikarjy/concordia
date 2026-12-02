# Concordia

Concordia is a CPU-first, observational multi-omics cohort-analysis workbench for synthetic, public, appropriately licensed, or de-identified derived feature tables.

It makes data quality, missing modalities, provenance, reproducibility, credibility checks, and verified evidence reports visible before publication. The current implementation stops at Phase 4.

## What is implemented

- Phase 1: authenticated project and dataset intake for bounded CSV/Parquet files, modality contracts, explicit missingness masks, quality warnings, acknowledgements, safe managed artifacts, provenance hashes, and restart-safe persistence.
- Phase 2: immutable dataset eligibility, plan preview and approval, registered CPU methods, deterministic held-out evaluation, durable runs and results, resource limits, cancellation/timeouts, and reproducible manifests.
- Phase 3: versioned credibility findings, fail-closed publication, hash/version/leakage/metadata/denominator checks, missingness disclosure, unsupported-conclusion checks, operator-only frozen evaluations, and separate development/held-out fault fixtures.
- Phase 4: immutable verified evidence bundles, deterministic offline Markdown/HTML reports, SQLite FTS5 retrieval, authorized artifact export, and bounded deterministic explanation fallback.

Registered analysis methods:

- `cohort_summary_v1` — descriptive cohort summary.
- `complete_modality_logistic_v1` — complete-modality CPU baseline.
- `modality_adaptive_gated_linear_v1` — mask-aware multi-omics method with explicit availability masks.

## Scope and safety boundaries

Concordia is descriptive and associational. It does not establish causation, clinical utility, treatment recommendations, or scientific novelty.

The MVP rejects raw genomes and sequences, pathogen data, direct identifiers, sensitive individual-level clinical records, interventions, experimental design, reidentification requests, arbitrary user code, filesystem paths, SQL, and unrestricted external model access. Optional language output is deterministic and cannot change computed results. No model, GPU, network service, or external credentials are required.

## Quick start

Requirements: Python 3.12 or 3.13 and [`uv`](https://docs.astral.sh/uv/).

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
CONCORDIA_LOCAL_TOKEN=local-dev-token \
  uv run uvicorn concordia_api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`. Authenticated API requests use `X-Concordia-Token: local-dev-token`. The local API is single-user and intended for loopback development; it is not hosted multi-user authorization.

## Reproduce the verified workflow

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv run python scripts/run_synthetic_demo.py
uv run python -c 'from concordia_core import run_frozen_evaluation; import json; print(json.dumps({k: run_frozen_evaluation(k) for k in ("development", "held_out")}, indent=2, sort_keys=True))'
# Verify a saved evidence bundle independently:
uv run python scripts/verify_evidence_bundle.py .concordia/artifacts/<bundle-artifact-id>.bin --artifact-root .concordia/artifacts
```

The frozen synthetic evaluation currently reports zero missed blocking cases and zero false positives on both fixture sets. The deterministic checklist baseline detects the development fault classes but misses the held-out fault classes. These results are engineering evidence only, not biological validation.

Run the quality gates:

```bash
uv run pytest -q
uv run ruff check packages services tests scripts
uv run mypy packages services
uv run alembic upgrade head
uv run alembic current
uv run pip-audit --strict
docker build --tag concordia:local .
```

The Phase 4 verification results and any warnings are recorded in `Concordia_Design/docs/STATUS.md`.

## API boundaries

Important routes include:

- `POST /api/v1/projects`
- `POST /api/v1/projects/{project_id}/datasets`
- `GET /api/v1/datasets/{dataset_id}/quality`
- `POST /api/v1/datasets/{dataset_id}/acknowledgements`
- `POST /api/v1/analysis-plans`
- `POST /api/v1/analysis-plans/{plan_id}/approve`
- `POST /api/v1/runs`
- `GET /api/v1/runs/{run_id}/results`
- `GET /api/v1/runs/{run_id}/manifest`
- `GET /api/v1/runs/{run_id}/findings`
- `GET /api/v1/runs/{run_id}/evidence`
- `GET /api/v1/runs/{run_id}/report?format=markdown|html`
- `GET /api/v1/evidence/search?q=...` — read-only FTS5 search over verified reports and findings.
- `GET /api/v1/artifacts/{artifact_id}` — authorized verified evidence artifact access.
- `POST /api/v1/runs/{run_id}/explanations` — deterministic grounded response; optional model adapters are not enabled.
- `POST /api/v1/evaluations` — requires `X-Concordia-Role: operator` in addition to the local token.

Blocked runs return no result or evidence data. Findings expose stable check identifiers, severity, reasons, evidence references, limitations, and suggested review without copying suppressed cells.

## Repository guide

- [`Concordia_Design/docs/STATUS.md`](Concordia_Design/docs/STATUS.md) — acceptance evidence, measured results, and limitations.
- [`Concordia_Design/IMPLEMENTATION_BACKLOG.md`](Concordia_Design/IMPLEMENTATION_BACKLOG.md) — phase backlog and scope boundaries.
- [`Concordia_Design/docs/adr/`](Concordia_Design/docs/adr/) — architectural decisions, including the multi-omics scope and durable Phase 2 runtime.
- [`Concordia_Design/evaluation/phase3-protocol.json`](Concordia_Design/evaluation/phase3-protocol.json) — frozen credibility protocol.
- [`tests/fixtures/phase3/`](tests/fixtures/phase3/) — separate development and held-out fault manifests.

Phase 5 and later work is intentionally not included in this release.
