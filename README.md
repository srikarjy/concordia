# Concordia

![Phase 6](https://img.shields.io/badge/phase-6%20integration-2ea44f)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776ab?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-canonical%20API-009688?logo=fastapi&logoColor=white)
![CPU first](https://img.shields.io/badge/compute-CPU--first-6f42c1)
![Local verification](https://img.shields.io/badge/verification-local%20tests%20recorded-2ea44f)

Concordia is a CPU-first observational multi-omics workbench for permitted derived feature tables. It connects bounded intake, missingness-aware analysis, independent credibility checks, and verifiable evidence through a React workbench, Python SDK, CLI, and read-only MCP server.

## About

Researchers can inspect how an observational multi-omics analysis was performed and whether its outputs are suitable for review. Concordia preserves modality availability masks, frozen plans, registered method versions, calibration and uncertainty fields, provenance hashes, credibility findings, and limitations from the API through every client.

The research direction is a modality-adaptive gated model under missing modalities with calibrated uncertainty. It remains an engineering hypothesis, not a novelty or biological-validation claim. Concordia is not a clinical decision system, causal inference engine, pathogen tool, sequence-design system, or unrestricted execution platform.

## Features

- Bounded CSV/Parquet intake for synthetic, public-derived, or de-identified derived multi-omics data.
- Quality and missingness reports with explicit warning acknowledgement and blocked states.
- Human-approved immutable analysis plans and deterministic CPU execution with idempotent run starts.
- Phase 3 credibility findings and Phase 4 hash-verified evidence bundles, Markdown/HTML reports, retrieval, and offline verification.
- Phase 5 React/TypeScript workbench with accessible tables, charts, provenance, findings, and exports.
- Phase 6 typed Python SDK, hierarchical CLI, and read-only MCP tools backed by the same FastAPI contracts.

## Architecture

```mermaid
flowchart LR
  UI[React researcher workbench] --> API[FastAPI /api/v1 canonical contracts]
  SDK[Python SDK] --> API
  CLI[Typer CLI] --> SDK
  MCP[Read-only MCP server] --> SDK
  API --> WF[Workflow and credibility gates]
  WF --> STORE[(SQLite metadata + managed artifacts)]
  WF --> EVID[Verified evidence and deterministic reports]
```

Clients do not calculate scientific results or access the database directly. The API reauthorizes object access, enforces scope and approval state, verifies artifacts, and returns stable error envelopes.

## Quick start

Requirements: Python 3.12 or 3.13, `uv`, Node.js/npm for the frontend, and Docker only for the optional image check.

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv run alembic upgrade head
CONCORDIA_LOCAL_TOKEN=local-dev-token \
  uv run uvicorn concordia_api.main:app --host 127.0.0.1 --port 8000
```

In another shell:

```bash
cd apps/web
npm ci
npm run dev
```

Open the Vite URL or `http://127.0.0.1:8000/`. Local authentication uses the process-configured `X-Concordia-Token`; it is not hosted multi-user authorization.

## Python SDK

```python
from concordia_sdk import ConcordiaClient

with ConcordiaClient("http://127.0.0.1:8000", "local-dev-token") as concordia:
    capabilities = concordia.capabilities()
    projects = concordia.list_projects()
    print(capabilities.schema_version, [project.name for project in projects])
```

The SDK exposes typed project, dataset, quality, plan, run, result, finding, manifest, evidence, report, artifact, and search operations. It has explicit authentication, authorization, validation, conflict, not-found, timeout, and transport exceptions. Only idempotent reads retry.

## CLI

```bash
export CONCORDIA_API_URL=http://127.0.0.1:8000
export CONCORDIA_LOCAL_TOKEN=local-dev-token
concordia --help
concordia projects list --json
concordia datasets quality DATASET_ID --json
concordia plans show PLAN_ID --json
concordia runs status RUN_ID --json
concordia evidence export RUN_ID --output bundle.json --yes
concordia evidence verify bundle.json --artifact-root .concordia/artifacts
```

Mutating commands require explicit confirmation unless `--yes` is supplied. The CLI never approves or executes an analysis automatically and does not perform scientific calculations.

## MCP

The MCP server is local and read-only. It calls the canonical API through the SDK and exposes capabilities, projects, datasets, quality, runs, results, findings, manifests, evidence summaries, bounded evidence search, and deterministic report summaries. It cannot create or approve plans, start or cancel runs, modify datasets, execute code or SQL, read arbitrary paths, or bypass suppressed evidence.

```bash
CONCORDIA_API_URL=http://127.0.0.1:8000 \
CONCORDIA_LOCAL_TOKEN=local-dev-token \
uv run python -m concordia_mcp.server
```

Local MCP protocol registration is tested in this repository. Claude Code/Desktop configuration must follow the installed client’s documented local MCP settings. ChatGPT custom MCP requires an eligible account/workspace and an authenticated HTTPS endpoint; localhost support is not claimed. Use the SDK/CLI report export when hosted MCP is unavailable.

## Reproducible example

The synthetic fixture is `tests/fixtures/synthetic_multiomics.json`. The deterministic workflow demonstration is:

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv run python scripts/run_synthetic_demo.py
uv run pytest -q
uv run python -c 'from concordia_core import run_frozen_evaluation; import json; print(json.dumps({k: run_frozen_evaluation(k) for k in ("development", "held_out")}, indent=2, sort_keys=True))'
```

For a published run, `concordia evidence export` downloads the API-authorized bundle and `concordia evidence verify` independently checks its canonical digest and referenced artifact hashes. Synthetic values are engineering fixtures, not biological evidence.

## Scientific evaluation

The frozen credibility evaluation reports development and held-out fault fixtures separately. The recorded Phase 3 result was precision 1.0 and recall 1.0 for both fixture sets, with no false positives or missed blocking cases. The deterministic baseline detected development faults but missed held-out blocking faults. These are small synthetic rule-check evaluations, not population performance, clinical validation, causality, or proof of model superiority.

## Limitations

- Fixtures are small and synthetic; no biological or clinical validation is claimed.
- The product is associational and cannot establish causation or recommend treatment.
- Local authentication is a single-user token boundary; hosted RBAC/OIDC is not implemented.
- Execution is local and CPU-first; distributed scheduling and hard-kill recovery are outside this phase.
- Optional language explanations remain deterministic and evidence-bound; no external model is required.
- MCP remote/hosted client compatibility depends on the actual client, account, HTTPS, and authorization configuration.

## Roadmap

- Phase 1 — ingestion and quality ledger: complete.
- Phase 2 — approved deterministic analysis runtime: complete.
- Phase 3 — credibility checks and frozen evaluation: complete.
- Phase 4 — evidence, reports, retrieval, and verification: complete.
- Phase 5 — scientist-facing workbench: complete.
- Phase 6 — SDK, CLI, and read-only MCP integrations: complete locally; hosted/remote MCP clients remain unverified.
- Phase 7 — release and research package: not started.

## Contributing and license

Run the verification commands below before submitting changes. Preserve scope boundaries, evidence provenance, and explicit blocked states. Do not add raw sequence, pathogen, clinical-action, causal, arbitrary-code, or unrestricted model functionality.

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv run pytest -q
uv run ruff check packages services tests scripts
uv run mypy packages services
uv run alembic upgrade head
uv run alembic current
uv run pip-audit --strict
docker build --tag concordia:phase6-local .
```

No license file is currently present in the repository. Add an owner-approved license before redistributing the project.
