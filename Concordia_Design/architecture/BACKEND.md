# Backend architecture

## Chosen architecture

The MVP is a modular monolith with a bounded worker process. Each phase is a module or lifecycle milestone, not a microservice. This minimizes resource overhead, networking, and debugging complexity on a Mac CPU.

```mermaid
flowchart TD
  UI[Web and CLI] --> API[FastAPI gateway]
  MCP[Read-only MCP] --> API
  API --> S[Project and plan services]
  API --> Q[Durable job store]
  S --> DB[(Metadata DB)]
  Q --> W[Isolated CPU worker]
  W --> CORE[Analysis and checks]
  CORE --> AR[(Artifact store)]
  CORE --> C[Versioned credibility checks]
  API --> AR
  API --> L[Optional explanation adapter]
  L --> AR
```

## Repository layout

```
apps/web/                 React UI, generated API client
services/api/             endpoints, auth, application services
services/worker/          job lifecycle and resource isolation
services/mcp/             read-only facade
packages/contracts/       JSON schema, Pydantic types, OpenAPI snapshots
packages/core/            intake, methods, checks, evidence; pure functions
packages/storage/         DB and artifact interfaces
packages/language/        optional retrieval and summarization
tests/fixtures/           synthetic examples, frozen expected outputs
tests/contract/           cross-boundary and schema checks
tests/e2e/                complete workflow, authorization and cancellation
docs/                     design, ADRs, research protocol
infra/                    Compose, proxy, CI
```

## Data persistence

`projects`, `memberships`, `datasets`, `quality_reports`, `acknowledgements`, `analysis_plans`, `runs`, `jobs`, `artifacts`, `findings`, `evidence_bundles`, `explanations`, `audit_events`. Foreign-key references include project ownership; unique constraints on idempotency tuple and relevant digest; append-only logical audit events. SQLite WAL and migration-managed schema, single writer/worker for local MVP; Phase 2 persists plans/runs/results through the existing generic local record adapter; Phase 3 persists versioned findings and blocked-run diagnostics through the same adapter; Phase 4 persists canonical evidence bundles and Markdown/HTML report artifacts and indexes permitted report/finding fragments in SQLite FTS5; Postgres optional when concurrency justifies it. Use UTC wall time and monotonic runtime measurements.

Artifacts stored separately under managed IDs, never user-supplied path. Save canonical metadata and hash bytes; normalize deterministic JSON serialization (sorted keys, no NaN). Preserve original and normalized input digests. Atomically commit file + record via staged write and recovery reconciliation. Hash alone is not tamperproof: for higher assurance use protected signing keys and restricted audit storage, not claims of immutability solely from a hash chain.

## Network and service boundaries

| Link | MVP | Hosted evolution | Security |
|---|---|---|---|
| Browser → gateway | same-origin/loopback HTTP | TLS HTTPS 443 | auth, CSRF/CORS, quotas |
| CLI → gateway | local HTTP | HTTPS | scoped token |
| API → worker | durable DB queue, no listener | private queue/DB TLS | separate identities; leases |
| Worker → artifacts | local managed path | HTTPS object API | read only assigned input, write scoped output |
| API → DB | SQLite file | private PostgreSQL TLS | least privilege |
| MCP → API | local HTTP | private HTTPS | delegated scoped identity |
| Client → MCP | stdio | HTTPS Streamable HTTP | project read-only auth |
| API → LLM | local loopback/subprocess | approved provider HTTPS | redacted evidence only, opt-in |

No worker or DB public port. Reverse proxy terminates TLS, restricts body sizes and forwards trusted headers only. If authentication is hosted, use established OIDC service rather than implementing custom OAuth. Resource budgets: initial limit 20 MB per upload, 100k aggregate rows, 2 concurrent jobs maximum (one on laptop), 60-second default compute deadline, 2 GB worker memory target. Validate actual limits on target hardware; tune with ADR and data policy.

## Observability and operations

JSON logs: timestamp, request/run ID, operation, status, duration, no values/credentials. Track queue depth, job failure categories, percentile latency, memory, canceled runs and report validation failures. Health checks do not disclose internal details. Backup metadata + artifacts together, restore to isolated test environment, verify checksums and access controls. Explicit retention and deletion policies with audit record. Deployment progression: native → Compose → synthetic hosted demo; defer Redis, Celery, Kubernetes and event brokers until load warrants them.
