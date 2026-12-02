# End-to-end workflow and interphase dependencies

```mermaid
flowchart TD
  A[Project and eligible data] --> B[Intake and QC]
  B --> C{Quality review}
  C -->|Blocked| X[Correct input]
  C -->|Approved| D[Freeze analysis plan]
  D --> E[CPU worker]
  E --> F[Credibility checks]
  F --> G{Evidence ready?}
  G -->|No| Y[Failure and diagnostics]
  G -->|Yes| H[Immutable evidence bundle]
  H --> I[Dashboard and export]
  H --> J[Read-only MCP and explanation]
```

## Handoff matrix

| Producer → consumer | Contract/artifact | Transport | Gate | Failure action |
|---|---|---|---|---|
| 0 → 1 | schema versions, artifact interface | Python module + JSON Schema | compatible schema | stop startup |
| 1 → 2 | manifest, QC, acknowledgement ID | database ref + local file/HTTPS object read | eligible type, digest, warnings acknowledged | reject plan |
| 2 → 3 | run manifest, results, diagnostics | durable job record + artifact refs | success, integrity, plan ID | mark failed |
| 3 → 4 | findings, evidence IDs and policy status | typed internal call + JSON | blocking checks resolved | quarantine bundle |
| 4 → 5 | report, chart specs, evidence bundle | HTTPS REST JSON | authorization, suppression | show blocked/empty state |
| 4/5 → 6 | permitted summaries | REST internally; MCP JSON-RPC externally | read-only scoped access | structured tool error |
| All → 7 | test reports, lockfiles, fixtures, manifests | CI artifacts | reproducibility and security gates | no release |

## Run state machine

`DRAFT_PLAN → APPROVED_PLAN → QUEUED → RUNNING → CHECKING → PUBLISHED`.
Terminal alternatives: `REJECTED`, `FAILED`, `CANCELLED`, `BLOCKED`. A run can reach `PUBLISHED` only after the analysis and credibility stages finish. Approved plans are immutable. Retry creates a new run ID referencing the same plan; the old status stays intact. Idempotency key returns the prior run for the same actor+operation+payload; a mismatch returns conflict.

## Example scientist journey

A researcher imports a permitted cohort/sample table with derived multi-omics feature blocks describing noninfectious observational cohorts. Aggregate tables remain supported where appropriate, but are not the sole scope. Concordia validates units and reports missing metadata (illustrative, not measured). The researcher acknowledges the warning and chooses a descriptive or mask-aware comparison. A frozen plan is executed on CPU. The engine returns estimates and applicable uncertainty alongside limitations. The credibility panel shows source and missingness warnings, then exports a report. The researcher can ask an eligible Claude or ChatGPT client to summarize the report; the answer includes evidence IDs and cannot alter the original.

## Recovery, traceability and latency

Every request has correlation ID; every job has run ID. Worker writes artifacts to a temporary location, verifies digest and atomically publishes metadata; interrupted jobs cannot appear successful. Reconcile stale jobs on restart using leases; cap retries and preserve failed logs. Progress is coarse and factual, based on completed stages; no fabricated percent. API status and job events exclude data values.

Phase 3 credibility checks are deterministic registered code over immutable Phase 1/2 artifacts. Any block finding leaves the run `BLOCKED`, suppresses result/evidence access, and preserves only non-sensitive reasons and evidence references. Acknowledgements are provenance records, never pass states. Phase 4 creates a canonical bundle only for a verified published run, verifies all referenced hashes before report/export, indexes only permitted fragments in SQLite FTS5, and falls back to the deterministic report when an optional explanation cannot be validated. MVP uses local loopback, local file system, SQLite jobs and one worker; production adapter can add Postgres and object storage without changing public contracts. Avoid cross-service network hops merely because phases are separate.
