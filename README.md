# Concordia

![Python](https://img.shields.io/badge/Python-3.12%2B-3776ab?logo=python&logoColor=white)
![CPU first](https://img.shields.io/badge/compute-CPU--first-6f42c1)
![Status](https://img.shields.io/badge/status-research%20package-orange)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)

Concordia is a CPU-first observational multi-omics research workbench for permitted derived feature tables. It connects bounded ingestion, missingness-aware analysis, credibility checks, verified evidence, and researcher-facing integrations without making clinical, causal, or biological-generalization claims.

## About

Concordia keeps modality availability, missingness masks, frozen analysis plans, registered method versions, calibration fields, provenance hashes, credibility findings, and artifact limitations visible from the FastAPI service through the React workbench, Python SDK, CLI, and read-only MCP server.

## Research question

Can a CPU-efficient modality-adaptive fusion model maintain useful predictive performance and calibration when one or more omics modalities are missing? The Phase 7 package freezes this question and its protocol, but the executed six-row synthetic evaluation is inconclusive and is not biological validation.

## Features

- Bounded CSV/Parquet intake with declared modality and data-policy metadata.
- Quality, missingness, provenance, acknowledgement, and blocked-state handling.
- Human-approved immutable plans and deterministic CPU execution.
- Independent credibility findings and hash-verified evidence bundles/reports.
- React/TypeScript scientist workbench with accessible tables and exports.
- Typed Python SDK, hierarchical CLI, and read-only MCP tools using canonical API contracts.
- Frozen synthetic evaluation protocol, versioned results, and reproducibility report.
- Admitted CLL real-data benchmark for IGHV classification using pinned public processed RNA/methylation packages, fold-local preprocessing, and missing-modality experiments.

## Architecture

```mermaid
flowchart LR
  UI[React workbench] --> API[FastAPI canonical API]
  SDK[Python SDK] --> API
  CLI[Typer CLI] --> SDK
  MCP[Read-only MCP] --> SDK
  API --> WF[Workflow and credibility gates]
  WF --> DB[(SQLite metadata)]
  WF --> EV[Verified evidence and reports]
```

Clients do not calculate scientific results or access storage directly. The server authorizes objects, enforces approvals and policy, verifies artifacts, and preserves blocked results.

## Quick start

Requirements: Python 3.12 or 3.13, `uv`, Node.js/npm for the frontend, and Docker only for the optional image check.

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv run alembic upgrade head
CONCORDIA_LOCAL_TOKEN=local-dev-token uv run uvicorn concordia_api.main:app --host 127.0.0.1 --port 8000
```

In another shell:

```bash
cd apps/web
npm ci
npm run dev
```

Authentication is the documented local single-user token boundary; hosted RBAC/OIDC is not implemented.

## Reproducible example

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv run python scripts/run_synthetic_demo.py
uv run python scripts/run_phase7_evaluation.py
uv run pytest -q
```

The evidence verifier independently checks a downloaded bundle and its referenced artifact hashes:

```bash
uv run python scripts/verify_evidence_bundle.py <bundle> --artifact-root .concordia/artifacts
```

The real-data benchmark is reproduced locally without committing source matrices:

```bash
Rscript scripts/fetch_cll_dataset.R data/real/cll
UV_CACHE_DIR=.uv-cache uv run python scripts/run_cll_evaluation.py
```

## Python SDK

```python
from concordia_sdk import ConcordiaClient

with ConcordiaClient("http://127.0.0.1:8000", "local-dev-token") as client:
    print(client.capabilities().schema_version)
    print([project.name for project in client.list_projects()])
```

The SDK exposes typed project, dataset, quality, plan, run, finding, manifest, evidence, report, artifact, and search operations. Reads retry within bounded limits; mutations require explicit caller actions.

## CLI

```bash
export CONCORDIA_API_URL=http://127.0.0.1:8000
export CONCORDIA_LOCAL_TOKEN=local-dev-token
concordia projects list --json
concordia datasets quality DATASET_ID --json
concordia runs status RUN_ID --json
concordia evidence export RUN_ID --output bundle.json --yes
concordia evidence verify bundle.json --artifact-root .concordia/artifacts
```

Mutations require explicit confirmation or `--yes`; the CLI cannot approve or execute an analysis automatically.

## MCP

The local MCP server is read-only and exposes authorized project, dataset, quality, run, result, finding, manifest, evidence-summary, search, report-summary, and capability tools. It cannot create or approve plans, start or cancel runs, modify datasets, execute code or SQL, read arbitrary paths, or bypass suppressed evidence.

```bash
CONCORDIA_API_URL=http://127.0.0.1:8000 \
CONCORDIA_LOCAL_TOKEN=local-dev-token \
uv run python -m concordia_mcp.server
```

Local protocol registration is tested in-repository. Remote Claude or ChatGPT connector support is not claimed; use an installed client’s current documentation and an authorized HTTPS deployment when available.

## Scientific methods and evaluation

Registered methods include `cohort_summary_v1` (descriptive), `complete_modality_logistic_v1`, and `modality_adaptive_gated_linear_v1`. Phase 7 ran 60 records across five fixed seeds and four modality conditions on the six-row synthetic fixture. In the observed condition, adaptive accuracy averaged 0.50 (range 0.00–1.00); under simulated protein, RNA, and both-modality missingness it averaged 0.20, 0.30, and 0.30 respectively. The complete-case method was unavailable under simulated missingness. These results are descriptive engineering checks, not evidence of superiority or biological validity.

See [the research report](Concordia_Design/evaluation/PHASE7_RESEARCH_REPORT.md), [the frozen protocol](Concordia_Design/evaluation/phase7-protocol.json), and [the reproducibility guide](Concordia_Design/docs/REPRODUCIBILITY.md).

The admitted CLL benchmark uses 188 labeled patients (104 IGHV-mutated, 84 unmutated) from 200 CLL records. On the 126-patient paired complete population, adaptive mean AUROC was 0.849 [descriptive bootstrap interval 0.777–0.913], versus 0.852 [0.780–0.916] for RNA-only logistic and 0.849 for concatenated logistic. Under natural missingness across all 188 labeled patients, adaptive AUROC was 0.724 [0.642–0.798]. These are cohort-specific predictive results, not clinical validation, biological mechanism, novelty, or superiority claims. See [the CLL report](Concordia_Design/evaluation/CLL_REAL_DATA_REPORT.md), [independent audit](Concordia_Design/evaluation/CLL_INDEPENDENT_AUDIT.md), [admission manifest](Concordia_Design/evaluation/cll-admission-manifest.json), and [related-work audit](Concordia_Design/evaluation/RELATED_WORK_AND_DATASETS.md).

## Limitations

The real-data benchmark is one public processed CLL cohort and does not establish external biological generalization. The six-row fixture remains an engineering check. Local authentication, distributed execution, hosted RBAC, and clinical utility remain limited. Concordia does not support raw sequence, pathogen, clinical-action, causal, or unrestricted model workflows.

## Project structure

- `packages/`: contracts, workflow, SDK, CLI, and MCP packages.
- `services/`: FastAPI service and migrations.
- `apps/web/`: React/Vite workbench.
- `Concordia_Design/`: scope, architecture, protocols, reports, and status.
- `scripts/`: reproducible demos, evaluation, and evidence verification.

## Roadmap

Phases 1–5 are merged in `main`; Phase 6 and Phase 7 remain open in PRs #2 and #3. Real-data validation is recorded in `d2de316`, and the independent scientific audit is recorded in `abe0ee3` on `audit/cll-scientific-validation`. These changes are ready for dependency-aware integration after the preceding PRs merge. The CLL result is informative but does not justify stable `v1.0.0` or model-superiority claims.

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md). Run the locked Python and frontend checks before submitting changes. No license file is currently present; redistribution rights for third-party data must not be inferred.
