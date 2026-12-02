# Reproducibility

Concordia's reproducible local path is CPU-only and uses the locked Python environment.

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv run alembic upgrade head
uv run python scripts/run_synthetic_demo.py
uv run python scripts/run_phase7_evaluation.py
uv run pytest -q
```

The Phase 7 protocol and generated results are versioned under `Concordia_Design/evaluation/`. The result manifest records the protocol and fixture SHA-256 values, interpreter, platform, runtime, and process-level peak RSS. Synthetic output is deterministic for the declared seeds within the documented numerical environment; timing and memory are not expected to be bit-for-bit portable.

Evidence bundles can be independently checked with:

```bash
uv run python scripts/verify_evidence_bundle.py <bundle> --artifact-root .concordia/artifacts
```

No GPU, paid API, cloud model, raw sequence, or external LLM is required.
