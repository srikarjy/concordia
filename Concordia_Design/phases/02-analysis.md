# Phase 2 — Deterministic cohort analysis and modality-adaptive ML

**Entry:** eligible validated dataset and acknowledged quality warnings. **Exit:** run executes a frozen descriptive/statistical or registered CPU ML plan and emits typed tables, predictions, calibration diagnostics and limitations.

## Build steps

1. Provide a fixed menu of descriptive operations and registered CPU ML methods: modality summaries, counts, proportions, means when appropriate, supported interval estimates, group summaries, descriptive comparisons, complete-modality baseline and mask-aware gated fusion. Do not infer unavailable variance or causal effects; return not-estimable with reasons.
2. Use a plan preview specifying input artifact ID, analysis method ID/version, analysis unit, groups, inclusion criteria, missingness policy and assumptions. Require human approval in UI/CLI. Plans freeze after approval.
3. Execute a deterministic worker: fetch immutable artifact, verify digest, validate plan, apply selected method from registry, enforce resource limits, write result table and diagnostics.
4. Preserve numerator/denominator, units, interval or calibration method, modality mask policy, sample counts, target definition and method ID in each allowed output. Explicitly label exploratory comparisons, unsupported assumptions and calibration failures.
5. Produce `RunManifest` with input and plan hashes, commit, dependency lock digest, runtime, warnings, status, result refs, split/calibration manifest and missing-modality evaluation manifest.

## Stack and interface

Python, NumPy, SciPy, statsmodels (only methods appropriate to observational derived-feature cohort/sample data), Polars, PyArrow; SQLite durable jobs for local MVP, bounded worker subprocess. `POST /api/v1/analysis-plans`, `POST /api/v1/analysis-plans/{id}/approve`, `POST /api/v1/runs` (202), `GET /api/v1/runs/{id}`, `GET /api/v1/runs/{id}/results`. Typed internal method registry; artifact reads by ID, not arbitrary path.

## Guardrails and testing

No arbitrary code, SQL, formulas, external URLs or unregistered methods supplied by user or LLM. No biological intervention or experimental optimization. Worker runs without network or credentials, with memory/CPU ceilings and cancellation. Check hand-computed fixtures, missing-modality patterns, leakage separation, deterministic re-runs, calibration coverage, zero denominators, and refusal when assumptions or target labels are unavailable. Assert job deadlines and retry only transient infrastructure faults.

**Handoff:** Phase 3 consumes run manifest, result and diagnostic refs. Statistics are never recomputed by the language layer.
