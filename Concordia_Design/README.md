# Concordia — architecture and implementation specification

**Version:** 1.0 design baseline · 2026-11-29 · **Status:** local Phases 0–7 implementation available; hosted hardening remains out of scope.

Concordia is a CPU-first scientist-facing workbench for analyzing **retrospective, noninfectious observational cohorts with derived multi-omics feature blocks**. A researcher brings a permitted synthetic, public, licensed, or de-identified dataset, identifies an observational question, runs a versioned statistical and ML evaluation, inspects data completeness and missing modalities, reviews calibrated uncertainty and limitations, and exports a reproducible evidence report. It is not an intervention design tool, clinical decision system, pathogen-analysis platform, sequence-generation system, or arbitrary biological execution environment.

The primary ML contribution to investigate is whether an explicit modality-adaptive representation with availability masks, gated fusion, and calibrated uncertainty improves robustness and communication when one or more omics modalities are missing. This is a research hypothesis, not established novelty. Compare against fixed CPU baselines and report held-out results without novelty overclaiming. A separate credibility workflow checks data quality, missingness, leakage, calibration, provenance, and unsupported claims. Start with synthetic and public non-sensitive derived feature tables; do not accept direct identifiers, raw sequences, constructs, pathogens, or sensitive individual-level clinical records in MVP.

## Read in order

1. [Research scope and validation](RESEARCH_SCOPE.md)
2. [Implementation phases](phases/00-foundation.md) through [release](phases/07-release.md)
3. [System workflow and handoffs](architecture/WORKFLOW.md), [API contracts](architecture/API_CONTRACTS.md), [backend](architecture/BACKEND.md), [security](architecture/SECURITY.md)
4. [Product and usage](USAGE_AND_INTEGRATION.md), [frontend](FRONTEND.md), [visualization](VISUALIZATION.md), [LLMs](LLM_STRATEGY.md)
5. [Technology and upstream repositories](TECH_STACK.md), [agent instructions](AGENTS.md), [Claude entrypoint](CLAUDE.md)

## Delivery sequence

| Phase | Outcome | Depends on | Target effort (solo estimate) |
|---|---|---|---|
| 0 | Contract-first skeleton and scope gates | — | 2–4 days |
| 1 | Data ingestion and quality ledger | 0 | 4–6 days |
| 2 | Deterministic cohort analysis and modality-adaptive ML engine | 1 | 5–8 days |
| 3 | Credibility checks and evaluation harness | 2 | 5–8 days |
| 4 | Evidence bundles and optional language layer | 3 | 4–6 days |
| 5 | Researcher-facing UI and charts | 1–4 | 5–8 days |
| 6 | Read-only MCP / CLI integrations | 4–5 | 3–5 days |
| 7 | Reproducible release and research report | 0–6 | 4–7 days |

MVP: phases 0–5, with deterministic/template-generated reports and no required LLM runtime. Full product follows after validation. CPU budgets and timelines are estimates to test. This rebuild is isolated to this repository and does not modify existing Concordia, BioLab MCP, GlucoPulse, or CellForge work.

## Architectural invariants

- One versioned source of truth: typed contracts and immutable evidence artifacts.
- Statistical values are computed by controlled code; language models cannot manufacture or modify them.
- ML models consume declared derived modality features, cannot change scope or provenance, and must emit calibrated uncertainty or an explicit not-estimable status.
- Server-side authorization on every project, run and artifact; no raw sensitive information sent to external models.
- Fail closed for invalid input, missing provenance, unsupported requests and resource exhaustion.
- Every stage has a testable entry/exit contract; later stages cannot silently bypass earlier gates.
- Local Mac CPU is first-class. No GPU, Kubernetes, distributed training, or cloud dependency required for MVP.

## Decisions needing owner review before implementation

1. Keep the name Concordia or rename the new product? Recommended: keep Concordia, label the new design v2.
2. Approve the retrospective cohort-summary scope and initial synthetic fixture. Recommended: approve; defer any new biological modality to independent scientific and safety review.
3. Choose ownership/licensing: Apache-2.0 for original code after checking dependencies; dataset and model licenses remain separate.
4. Choose local-only MVP versus hosted demo. Recommended: local-only first; hosted demo synthetic data only.

