# Technology inventory and upstream open-source repositories

Definitive MVP stack is deliberately small. Links are upstream references/selected candidates (not a completed license, security or compatibility audit); pin versions after smoke tests on target Apple Silicon. No code copied automatically. Check upstream license, redistribution and attribution independently; use approved versions and maintain dependency inventory. Alternatives are not installed by default.

| Layer | Core choice | Upstream |
|---|---|---|
| Python tooling | uv, Ruff, mypy, pytest | [uv](https://github.com/astral-sh/uv), [Ruff](https://github.com/astral-sh/ruff), [mypy](https://github.com/python/mypy), [pytest](https://github.com/pytest-dev/pytest) |
| API and contracts | FastAPI, Pydantic, HTTPX | [FastAPI](https://github.com/fastapi/fastapi), [Pydantic](https://github.com/pydantic/pydantic), [HTTPX](https://github.com/encode/httpx) |
| Persistence | SQLite, SQLAlchemy, Alembic | [SQLite](https://sqlite.org/), [SQLAlchemy](https://github.com/sqlalchemy/sqlalchemy), [Alembic](https://github.com/sqlalchemy/alembic) |
| Tables | Polars, Arrow/Parquet | [Polars](https://github.com/pola-rs/polars), [Arrow](https://github.com/apache/arrow) |
| Statistics | NumPy, SciPy, statsmodels | [NumPy](https://github.com/numpy/numpy), [SciPy](https://github.com/scipy/scipy), [statsmodels](https://github.com/statsmodels/statsmodels) |
| Testing | Hypothesis, Playwright, Vitest | [Hypothesis](https://github.com/HypothesisWorks/hypothesis), [Playwright](https://github.com/microsoft/playwright), [Vitest](https://github.com/vitest-dev/vitest) |
| Reports | Jinja2, JSON Schema | [Jinja](https://github.com/pallets/jinja), [JSON Schema](https://json-schema.org/) |
| CLI | Typer | [Typer](https://github.com/fastapi/typer) |
| Frontend | React, TypeScript, Vite | [React](https://github.com/facebook/react), [TypeScript](https://github.com/microsoft/TypeScript), [Vite](https://github.com/vitejs/vite) |
| UI/data | Tailwind, Radix, TanStack Query | [Tailwind](https://github.com/tailwindlabs/tailwindcss), [Radix](https://github.com/radix-ui/primitives), [Query](https://github.com/TanStack/query) |
| Visuals | Vega-Lite, react-vega | [Vega-Lite](https://github.com/vega/vega-lite), [react-vega](https://github.com/vega/react-vega) |
| Integration | official MCP Python SDK, compatible FastMCP optional | [MCP SDK](https://github.com/modelcontextprotocol/python-sdk), [FastMCP](https://github.com/jlowin/fastmcp) |
| LLM optional | HF Hub, Sentence Transformers, ONNX Runtime, llama.cpp | [HF Hub](https://github.com/huggingface/huggingface_hub), [Sentence Transformers](https://github.com/UKPLab/sentence-transformers), [ONNX Runtime](https://github.com/microsoft/onnxruntime), [llama.cpp](https://github.com/ggml-org/llama.cpp) |
| Observability & release | OpenTelemetry, Docker Compose, pip-audit, Trivy | [OpenTelemetry](https://github.com/open-telemetry/opentelemetry-python), [Compose](https://github.com/docker/compose), [pip-audit](https://github.com/pypa/pip-audit), [Trivy](https://github.com/aquasecurity/trivy) |

## Repositories to study, not automatically integrate

- [vizdataquality](https://github.com/royruddle/vizdataquality): missingness patterns and visual comparator.
- [Great Expectations](https://github.com/great-expectations/great_expectations): data validation concepts, compare complexity to own narrow checks.
- [Frictionless](https://github.com/frictionlessdata/frictionless-py): tabular data descriptors and validation.
- [RO-Crate](https://www.researchobject.org/ro-crate/): research packaging concepts and potential export interoperability.
- [DuckDB](https://github.com/duckdb/duckdb): optional embedded analytics; not required when Polars suffices.
- [Pandera](https://github.com/unionai-oss/pandera): candidate validation layer; adopt only if simpler than direct schemas.
- [MLflow](https://github.com/mlflow/mlflow): optional experiment trace comparison; not a mandatory tracking service.
- [PostgreSQL](https://github.com/postgres/postgres): hosted concurrency migration, not needed for laptop MVP.

## Do not introduce prematurely

Kubernetes, Celery/Redis clusters, Kafka, vector DB services, remote workflow orchestration, GPU inference, multi-agent execution, bespoke OAuth server, unbounded notebooks. Add only after measured bottleneck and reviewed ADR. FTS5 is adequate for early evidence search; optional embeddings use local store. Use dependency injection for storage/queue/provider adapters to preserve future migration path.

## Maintenance checklist

Before selecting any pinned version: verify upstream license and maintenance status, CVE advisories, package checksum and correct project, supported architecture, interoperability, binary distribution and transitive dependencies. Record decision and license inventory in `docs/adr/`. CI fails on unreviewed breaking schema changes or high-impact dependency findings; do not auto-patch unreviewed scientific dependencies without re-running evaluation.
