# Security, privacy and scientific guardrails

## Threat and trust model

Untrusted sources: uploaded tables, documents, user text, remote model output, MCP arguments, browser clients, upstream dependency packages. Trusted computing base: reviewed application code, pinned dependencies, approved method registry, storage authority, auth configuration and operator-controlled release process. Data is not trusted merely because it came from a paper or model.

| Boundary | Risk | Defensive control | Verification |
|---|---|---|---|
| Browser/API | unauthorized access, accidental disclosure | auth, project RBAC, limits, CSRF/CSP | role & cross-project tests |
| Intake/parser | malicious or unsupported file, excessive resources | strict schemas, explicit allowed formats, sandboxed parsing, bounded memory | malformed and oversized fixture tests |
| Plan/worker | unapproved work or stale plan | immutable plan digest, state validation, allowlisted methods, timeouts | state transition and cancellation tests |
| Worker/artifact | incorrect or corrupted data | digest verify, atomic publication, scoped access | corrupted fixture rejected |
| Evidence/model | hallucination, untrusted instructions, leakage | redaction, context separation, citations, output schema, fallback | harmless adversarial text fixtures and fidelity tests |
| MCP/API | overbroad data access or accidental action | read-only tools, scoped identities, server-side authorization | deny invalid scope/IDs and writes |
| Supply chain | compromised dependency | pins, trusted registry, reviews, SBOM, audit | CI checks and release review |

## Authorization and network

Local single-user mode bound to loopback with explicit local token/session; do not mistake localhost access for multi-user auth. Hosted: user OIDC identity, project roles owner/editor/viewer, service identity limited by role and operation. Deny default, reauthorize every object even if UUID known, short-lived tokens, no secrets in URLs or logs. Use TLS and restricted private network; no unrestricted external fetch, credentials or shell in worker/model. Limit outbound model traffic to explicitly configured destinations; default offline. Revoke access and expire sessions; separate development and production.

Phase 6 SDK and CLI keep the token in process memory and use bounded HTTPX timeouts. Only idempotent reads may be retried. Mutations require explicit CLI confirmation unless `--yes` is supplied for a scripted local workflow; no client can approve or execute without the API state gate. The MCP facade is read-only and calls the API rather than the database. MCP output is bounded, evidence text is untrusted content, and no tool accepts filesystem paths, SQL, code, credentials, or model-execution requests.

## Privacy and biological scope

MVP accepts synthetic, public, appropriately licensed, de-identified or aggregate human noninfectious observational information with derived multi-omics feature blocks. Reject raw genomes, biological sequences, direct identifiers, pathogenic-agent information, experimental design or optimization, reidentification requests and sensitive individual-level clinical records; do not add unrestricted plugins, model tools or user-provided code. No wet-lab instructions, intervention recommendations, sequences, clinical actions or causal claims. Any new data category requires documented scope and independent review; no model can change policy or approvals. Suppress small groups on exports under defined policy (choose threshold with owner review; not a claim of differential privacy). Treat data-use terms and consent as prerequisites. Do not send confidential inputs to third parties by default.

## LLM-specific controls

Prompts separate instructions from evidence text; provider is never authorized to execute actions. Use a narrow evidence-only context with source IDs. Validate JSON shape, allowed evidence IDs and exact numerical values against authoritative results. Refuse unsupported requests, and keep warnings in successful explanations. No unrestricted external tools or retrieval, no automatic model downloads at runtime, no remote model custom code. A failed verifier cannot release a model-generated result; use deterministic report instead.

## Release gates

Required tests: project isolation, non-public worker, authorization of artifact exports, token expiry, size/time/resource limits, rejected unsupported input, immutable approval, cancellation, corrupted artifact, missing evidence, untrusted instruction fixture, data minimization, backup/restore. Maintain a threat model/ADR, dependency inventory and incident response plan. No automated offensive scanning or exploit reproduction is part of scope. No compliance, safety certification or privacy guarantee without separate assessment.
