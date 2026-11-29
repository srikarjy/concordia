# Phase 1 — Data intake, validation and quality ledger

**Entry:** schemas and project persistence from Phase 0. **Exit:** eligible observational multi-omics CSV/Parquet tables with derived feature blocks can be validated and registered; invalid or out-of-scope inputs are rejected without publication.

## Build steps

1. Add a project with purpose, owner, allowed data category, license and storage profile. Require user declaration that data is suitable for scope.
2. Upload must be local file or explicit approved catalog fixture; no arbitrary URL downloads or executable file formats. Check byte limits, format, encoding, column count, file type, file signature, and safe filenames.
3. Normalize permitted table schema: cohort/sample label, group/time label (optional), modality and feature identifiers, declared outcome/label, aggregate count when applicable, unit and summary fields, missing-count field, source ID and feature provenance. Preserve input byte hash and normalized hash separately. Never silently infer units or modify original.
4. Profile null counts, duplicate keys, invalid units, inconsistent counts and out-of-range declared summary values. Warn for sparse groups; suppress small cells in public views under configured policy.
5. Store immutable normalized artifact and quality report; quarantine failures and surface actionable errors. Require user review of warnings before analysis planning, including missing-modality and leakage-risk warnings.

## Stack and API

Polars, PyArrow, Pydantic, Pandera (optional after benchmark), SQLAlchemy, SQLite + local artifact files. `POST /api/v1/projects`; `POST /api/v1/projects/{id}/datasets` multipart upload; `GET /api/v1/datasets/{id}`; `GET /api/v1/datasets/{id}/quality`; `POST /api/v1/datasets/{id}/acknowledgements` (human only).

Browser → API HTTPS in hosted mode (loopback HTTP in dev); API → artifact adapter local filesystem / hosted HTTPS S3-compatible interface; shared typed internal methods for parser and profiler. Return references, never raw table blobs in control responses.

## Security and acceptance

Owner authorization, bounded parser memory, no shell execution, file path normalization, no outbound parser network, request quotas, reject unexpected columns/categories and sensitive data declarations. Test duplicate, corrupt, zero-row, unit mismatch, missing metadata and cross-project access. Publish quality report only on allowed input. Content hash is an integrity check, not proof of source authenticity.

**Handoff:** Phase 2 requires immutable `DatasetManifest`, accepted quality status and warning acknowledgement reference. Phase 5 reads quality aggregates; only authorized data is exposed.
