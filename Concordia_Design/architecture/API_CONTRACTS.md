# API contracts — version 1 (proposed)

All identifiers are opaque UUIDs, timestamps UTC ISO-8601, byte digests SHA-256 hex, schema versions explicit. JSON over HTTPS with content type validation. Local loopback exception for development. OpenAPI generated from Pydantic; clients must not derive meaning from IDs. Use stable error codes, HTTP status, correlation ID; never return internal stack traces.

## Resource endpoints

| Method and path | Request | Response / status | Authorization |
|---|---|---|---|
| GET `/health/live`, `/health/ready` | none | minimal readiness 200/503 | internal or limited public |
| GET `/api/v1/capabilities` | none | supported schema/methods 200 | authenticated |
| POST `/api/v1/projects` | name, purpose, data policy | project 201 | owner create |
| GET `/api/v1/projects` | cursor, limit | permitted page 200 | membership |
| GET `/api/v1/projects/{id}/datasets` | none | permitted dataset manifests 200 | membership |
| GET `/api/v1/projects/{id}/runs` | none | permitted run summaries 200 | membership |
| POST `/api/v1/projects/{id}/datasets` | multipart, metadata | manifest 201 | editor |
| GET `/api/v1/datasets/{id}` | none | manifest 200 | member |
| GET `/api/v1/datasets/{id}/quality` | none | QC report 200 | member |
| POST `/api/v1/datasets/{id}/acknowledgements` | warning IDs, digest | `QualityAcknowledgement` 201 | human editor |
| POST `/api/v1/analysis-plans` | dataset ID, operation ID, approved options | plan preview 201 | editor |
| GET `/api/v1/analysis-plans/{id}` | none | immutable plan 200 | membership |
| POST `/api/v1/analysis-plans/{id}/approve` | digest, confirmation | approved plan 200 | human editor |
| POST `/api/v1/runs` | plan ID, idempotency key header | run 202 | human editor |
| GET `/api/v1/runs/{id}` | none | run status 200 | member |
| POST `/api/v1/runs/{id}/cancel` | none | status 202 | owner/editor |
| GET `/api/v1/runs/{id}/results` | cursor, limit | authorized summaries 200 | member |
| GET `/api/v1/runs/{id}/manifest` | none | provenance manifest 200 | member |
| GET `/api/v1/runs/{id}/findings` | severity filter | report 200 | member |
| POST `/api/v1/evaluations` | frozen fixture set and protocol ID | evaluation result 200 | operator only |
| GET `/api/v1/runs/{id}/evidence` | none | verified bundle and permitted evidence 200 | member |
| GET `/api/v1/runs/{id}/report` | `format=markdown|html` | deterministic report 200 | member |
| GET `/api/v1/evidence/search` | bounded FTS query and limit | evidence IDs, excerpts, source metadata 200 | member |
| POST `/api/v1/runs/{id}/explanations` | bounded question | validated grounded explanation 200 | member + policy |
| GET `/api/v1/artifacts/{id}` | none | authorized artifact 200 | membership + sensitivity policy |

## Core payloads

```json
{
  "schema_version": "1.0",
  "dataset_id": "uuid",
  "project_id": "uuid",
  "data_category": "synthetic_multiomics",
  "source_label": "demo fixture",
  "license": "fixture-license",
  "original_sha256": "<hex>",
  "normalized_artifact_id": "uuid",
  "normalized_sha256": "<hex>",
  "quality_status": "review_required",
  "quality_report_id": "uuid"
}
```

`ModalitySpec`: stable modality ID, display label, feature namespace, source/provenance reference, unit policy and allowed missingness policy. `QualityReport`: dataset ID, digest, eligible flag, row/category counts, modality inventory, permitted field and modality missingness summaries, leakage/calibration warnings, warnings [{id, rule_id, severity, message}], blocked reasons. `AnalysisPlan`: plan ID, dataset ID, QC acknowledgement ID, artifact digest, analysis unit, operation ID/version, declared target, modality set, missing-modality policy, split/calibration policy, validated options, assumption notes, plan hash, state. `Run`: run ID, plan ID/hash, status, stage, attempt, resource limits, timestamps, result refs, calibration refs, missing-modality evaluation refs, failure code. Every mutation checks state and role.

`QualityAcknowledgement`: acknowledgement ID, dataset ID, quality report ID, reviewed quality digest, the complete warning ID set, and UTC acknowledgement time. Acknowledgement records preserve review provenance; they never convert an ineligible or blocked quality report into an eligible dataset.

`RunManifest`: run and plan IDs, input artifact ID/hash, plan hash, registered method ID/version, source commit, lock digest, runtime, peak memory, terminal status, result/diagnostic artifact IDs and hashes, split/calibration/missing-modality manifests, limitations, manifest digest, and creation time. `RunManifest` is published only after result and diagnostic artifacts are written and verified.

Phase 6 clients use the same `/api/v1` routes and `X-Concordia-Token` local authentication header. GET/HEAD requests may be retried by clients after transport or 502/503/504 failures; mutations are never silently retried. `POST /api/v1/runs` accepts an optional `Idempotency-Key` header and the server returns the existing run for the same approved plan/key. Clients must treat `401`, `403`, `404`, `409`, `413`, and `422` as explicit failures and must not infer scientific state from HTTP success alone.

`ResultRow`: evidence ID, metric, value or null, unit, denominator or null, uncertainty bounds or null, uncertainty method or null, calibration status or null, modality mask or null, applicability status, evidence artifact ID. Never substitute zero for missing. `Finding`: stable finding ID, check ID/version, severity, reason, evidence references, limitation, and suggested review. Acknowledgement of a Phase 1 warning never changes a Phase 3 finding to a pass. `EvidenceBundle`: bundle ID, run ID, manifest digest, source and result refs, findings, provenance, calibration and missing-modality summaries, limitations, bundle digest, bundle/report artifact IDs and hashes. Evidence payloads are canonical JSON and are verified against every referenced artifact before export. `EvaluationResult`: frozen protocol ID/version, fixture set, precision/recall, false positives, missed blocking cases, runtime, memory, limitations, and result digest. `Explanation`: source bundle ID, provider/model version, claim array, verified evidence IDs, validation status, source status, and fallback status. Reports are deterministic and offline.

## Error envelope

```json
{"error":{"code":"PLAN_NOT_APPROVED","message":"Approve the plan before starting a run.","request_id":"uuid","retryable":false}}
```

400 invalid request; 401 unauthenticated; 403 forbidden; 404 not found (including inaccessible IDs when appropriate); 409 state change/idempotency conflict; 413 payload too large; 422 invalid schema or analysis not applicable; 429 quota; 503 dependency unavailable. Limit pagination (default 50, maximum 200); request body and response size caps. Every artifact access reauthorizes project membership and sensitivity. Never accept a filesystem path or user SQL.

## Compatibility and tests

Generate client from checked-in OpenAPI; freeze contract fixtures for each phase; breaking changes require new API version/ADR. Use request validation, response schema validation, mock adapters, and end-to-end contract tests. SSE optional for status updates only, with reconnection from last event or status query; polling remains fallback. MCP is a read-only translation of authorized API responses, not a separate computation path.
