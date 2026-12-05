# Deployment guidance

Concordia v0.8.0 is a local research-software prerelease. Docker builds and
local FastAPI/React workflows are verified; this document does not claim that
the application is production-ready, clinically validated, HIPAA compliant, or
appropriate for hosted multi-user research without additional controls.

## Verified locally and in CI

- FastAPI health, authentication, data-policy checks, approval transitions,
  credibility gates, artifact authorization, and evidence verification.
- SQLite metadata initialization and Alembic migrations on fresh isolated
  databases.
- CPU-bounded synthetic runs and the public processed CLL audit workflow.
- Desktop/mobile Chromium workflow tests with axe-core checks.
- Docker image build with local datasets excluded from the build context.

## Current local architecture

- FastAPI owns scientific state transitions and calculations.
- SQLite stores local metadata and FTS evidence indexes.
- The local filesystem stores artifacts under the configured data root.
- The worker is in-process and CPU-first.
- The browser uses a local token boundary; the token is not stored in browser
  storage.
- SDK, CLI, and MCP use the canonical API contracts; MCP remains read-only.

## Not verified for hosted deployment

- Multi-user isolation, RBAC/OIDC, tenant separation, and distributed job
  concurrency.
- High availability, durable worker queues, crash recovery, backups, restore
  drills, and artifact replication.
- Production TLS termination, rate limiting, WAF behavior, secret rotation,
  centralized logs, metrics, tracing, and incident response.
- SQLite write concurrency or filesystem artifact behavior at research-team
  scale.
- Formal penetration testing, privacy review, or regulatory compliance.

## Not supported

Concordia does not support raw genomic sequence workflows, pathogen workflows,
clinical decisions, causal/intervention claims, arbitrary code or SQL execution,
public unrestricted multi-user access, GPU-only models, paid model services, or
unauthorized external data sharing.

## Practical deployment checklist

Before any hosted use, an operator should:

1. Replace the local token with an audited authentication and authorization
   layer.
2. Put FastAPI and the static frontend behind HTTPS and a restrictive origin
   policy.
3. Replace SQLite/filesystem assumptions with a reviewed transactional database
   and durable artifact store, or document a tightly bounded single-user mode.
4. Add request size/rate limits, secret management, structured audit logging,
   retention/deletion controls, backups, and restore verification.
5. Define worker concurrency, cancellation, timeout, resource quotas, and crash
   recovery behavior.
6. Run dependency, license, privacy, threat-model, accessibility, and external
   security reviews before accepting sensitive data.
