# Concordia local synthetic demo

This walkthrough exercises the public synthetic fixture through the same local
FastAPI, React, SDK, CLI, and evidence-verification paths used by the browser
tests. It does not download or require the CLL source data.

## Prerequisites

- Python 3.12 or 3.13
- `uv`
- Node.js/npm for the web UI
- A CPU-only machine; no paid API or GPU is required

## Start the local services

From the repository root:

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
mkdir -p .concordia
uv run alembic upgrade head
CONCORDIA_LOCAL_TOKEN=local-dev-token uv run uvicorn concordia_api.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd apps/web
npm ci
npm run dev -- --host 127.0.0.1 --port 4173
```

Open <http://127.0.0.1:4173/projects> and enter `local-dev-token` when prompted.

## Guided workflow

1. Create a synthetic multi-omics project and declare its observational purpose.
2. Upload `tests/fixtures/phase6_synthetic.csv` with RNA and protein modalities.
3. Inspect missingness and acknowledge the visible quality warning.
4. Create the exact plan preview and explicitly approve it.
5. Start the bounded CPU run and wait for the published terminal state.
6. Review typed results, uncertainty/limitations, and credibility findings.
7. Open the evidence explorer and download the deterministic Markdown report.

The browser workflow is automated in
`apps/web/e2e/researcher-workflow.spec.ts` and runs against real FastAPI routes.
The checked-in screenshots below are captured from this synthetic workflow.

![Project overview](assets/screenshots/project-overview.png)

![Dataset quality and missingness](assets/screenshots/dataset-quality.png)

![Analysis approval](assets/screenshots/analysis-approval.png)

![Results and credibility findings](assets/screenshots/analysis-results.png)

![Verified evidence explorer](assets/screenshots/evidence-explorer.png)

## Scripted verification

The SDK/MCP/evidence path can run without a separate server:

```bash
CONCORDIA_INPROCESS=1 CONCORDIA_DATA_ROOT=/tmp/concordia-demo-data \
  uv run python scripts/run_phase6_integration.py
```

The output reports a published synthetic run, matching SDK/MCP result and
finding counts, and `"verified": true` for the evidence bundle. The standalone
synthetic engineering checks are:

```bash
uv run python scripts/run_synthetic_demo.py
uv run python scripts/run_phase7_evaluation.py
```

The CLI entry point is `concordia`, for example:

```bash
concordia --help
concordia capabilities --json
```

## Troubleshooting and cleanup

- If migration is run before the API has created its data directory, run
  `mkdir -p .concordia` first.
- The local token is kept in memory by the browser and is not written to
  localStorage.
- Stop the two foreground processes with `Ctrl-C`.
- Remove only local generated state with `rm -rf .concordia` if a clean demo is
  needed. Do not place public or restricted biological source data there.
