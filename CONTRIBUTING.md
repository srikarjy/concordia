# Contributing

Contributions must preserve Concordia's CPU-first observational scope, server-side credibility gates, explicit missingness, provenance, and evidence verification.

Install and verify locally:

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv run pytest -q
uv run ruff check packages services tests scripts
uv run mypy packages services
cd apps/web && npm ci && npm test -- --run && npm run build
```

Do not add raw genomic sequence, pathogen, clinical-action, causal, arbitrary-code, or unrestricted model functionality. Pull requests should describe measured checks, unresolved limitations, and whether results are synthetic or real-data.
