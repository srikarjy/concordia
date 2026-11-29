# Concordia

Concordia is a local, CPU-first observational multi-omics cohort workbench. It accepts synthetic or permitted derived feature tables, records modality missingness explicitly, evaluates leakage-resistant cohort splits, compares a simple baseline with a mask-aware gated linear method, reports calibration and abstention, and exports deterministic evidence.

It does not accept raw sequences, pathogens, direct identifiers, sensitive clinical records, interventions, causal claims, or arbitrary code. The optional language path is a deterministic template adapter in the local release; it cannot alter measurements.

## Run locally

```bash
uv sync --locked
CONCORDIA_LOCAL_TOKEN=local-dev-token uv run uvicorn concordia_api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/` for the scientist workflow. The local API requires `X-Concordia-Token: local-dev-token` for non-health endpoints.

Run the complete synthetic workflow and tests:

```bash
uv run python scripts/run_synthetic_demo.py
uv run pytest
uv run ruff check packages services tests apps
uv run mypy packages services
uv run pip-audit --strict
```

The REST client is `concordia_sdk.ConcordiaClient`, the CLI entry point is `concordia`, and the read-only MCP server is `uv run python -m concordia_mcp.server`. MCP tools retrieve authorized projects, run status, findings, and deterministic reports; they cannot upload, approve, execute, or modify work.

See [Concordia_Design/README.md](Concordia_Design/README.md), [STATUS.md](Concordia_Design/docs/STATUS.md), and [ADR-0001](Concordia_Design/docs/adr/0001-multiomics-scope-and-ml-contribution.md) for the scientific scope and implementation record.
