# Phase 4 — Evidence bundles and constrained language layer

**Entry:** completed run and credibility findings. **Exit:** reproducible bundle, deterministic report and optional grounded prose.

1. Build immutable evidence bundle: approved plan, manifest, quality report, permitted result summaries, findings, source IDs, chart specs, software/model metadata, checksums. Exclude suppressed groups and confidential records.
2. Create deterministic Markdown/HTML template report; include limitations, missingness, estimates, uncertainty, provenance and no causal claims. Export works without model service.
3. Build a read-only SQLite FTS5 retrieval index over permitted documentation and report fragments. Return stable evidence IDs, excerpts, and source metadata. No vector database or hosted embedding dependency is part of Phase 4.
4. Implement optional language adapter for general-language summarization only. Send bounded, permitted evidence and a constrained output schema (`claims`, `evidence_ids`, `limitations`). Verify every claim reference exists; numerics and units must exactly match evidence. Unsupported text is omitted or replaced by template output.
5. Evaluate claim attribution, numeric fidelity, omission of limitations, untrusted-content handling and refusal. Disable model if validation or service fails; report source status.

**Stack:** bounded offline templates, JSON Schema/Pydantic, SQLite FTS5, and an optional adapter boundary that is disabled unless explicitly configured. `GET /api/v1/runs/{id}/evidence`, `GET /api/v1/runs/{id}/report`, `POST /api/v1/runs/{id}/explanations` with bounded question; `GET /api/v1/artifacts/{id}`.

**Network / security:** model adapter receives redacted text, never filesystem paths, credentials, database access or tools. Local process / localhost; external provider HTTPS only after consent, project policy and allowed-domain check. Model responses treated as untrusted; no automatic execution or new analysis authorization. Evidence returns a content digest, model outputs versioned separately.

**Acceptance:** zero unsupported numeric values permitted in published report; missing citation causes fail-closed template fallback; reproducible report without network; tested privacy and refusal behavior. Phase 5 renders bundles; Phase 6 exposes approved read-only summaries.
