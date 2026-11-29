# Phase 0 — Foundation, ADRs and contracts

**Entry:** owner approves research scope. **Exit:** typed skeleton starts locally and CI validates contract fixtures.

## Build steps

1. Establish monorepo: `apps/web`, `services/api`, `packages/contracts`, `packages/core`, `tests/fixtures`, `docs`, `infra`.
2. Initialize Python 3.12 + uv, TypeScript + pnpm, pre-commit, Ruff, mypy, pytest, ESLint. Lock dependencies; record architecture decisions (ADRs).
3. Implement shared Pydantic types: `Project`, `ModalitySpec`, `DatasetManifest`, `QualityReport`, `AnalysisPlan`, `Run`, `EvidenceBundle`, `ErrorEnvelope` (see API specification). Contracts must represent modality availability, feature provenance, prediction target, calibration policy and not-estimable reasons without embedding model logic. Commit OpenAPI snapshot and versioned schema examples.
4. Local backend skeleton with health/readiness, SQLite migrations, filesystem artifact adapter, and fake worker. Create a deterministic synthetic multi-omics cohort/sample fixture only.
5. Set CI: lint, types, unit tests, schema-diff check, dependency audit, secret scan, container build. Tests must not need internet.

## Stack and interface

FastAPI, Pydantic, SQLAlchemy/Alembic, SQLite, uv, Pytest, GitHub Actions. React/TypeScript client shell. `GET /health/live`, `GET /health/ready`, `GET /api/v1/capabilities`; shared Python imports, generated TypeScript client through OpenAPI. Local HTTP loopback; no public ingress or external model keys.

## Gates and failure behavior

- Input schemas reject unknown fields; version included in every persisted record.
- Scope policy is explicit allowlist and denies unknown tasks, raw sequences, direct identifiers, pathogens, interventions and sensitive individual-level records; test disallowed input classifications with harmless fixtures.
- Dev secrets are not committed; fake auth only in test mode. No user data permitted before Phase 1 controls.
- CI passes deterministically; fresh checkout builds and runs without GPU. Record exact environment and fixture hash.

**Handoff:** Phase 1 consumes project/dataset contracts and artifact adapter; no later phase may introduce incompatible types without ADR and migration.
