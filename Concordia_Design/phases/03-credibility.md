# Phase 3 — Credibility checks and evaluation harness

**Entry:** completed Phase 2 run. **Exit:** machine-readable warning and evidence ledger plus a repeatable evaluation suite.

## Steps

1. Implement checks for missingness and missing-modality disclosure, cohort/unit inconsistency, ambiguous grouping, insufficient metadata, feature leakage, calibration failure, unsupported conclusions, report denominator mismatch, data version drift and reproducibility completeness.
2. Each finding includes check ID/version, severity (`info`, `warning`, `block`), evidence references, explanation, limitations and suggested data-quality review. No suggestions for wet-lab or intervention activities.
3. Build synthetic fixtures with known expected errors and independently labeled rule outcomes. Freeze held-out fixture manifest before evaluation. Keep regression fixtures separate from evaluation fixtures.
4. Compare the manual checklist, deterministic QC baselines, complete-modality baseline and mask-aware ML method; measure fault-detection precision/recall, calibration, missing-modality degradation, false positives, missed blocks, runtime and RAM. Analyze failures transparently.
5. Set release conditions: no missed blocking cases in required regression suite, no false claims of numerical evidence, identical canonical numerical result across reruns within documented tolerance; held-out results reported as measured, never selected to make product look good.

## Stack and API

Pydantic rule records, pytest/Hypothesis, NumPy for descriptive evaluation, JSON/Parquet result artifacts. `GET /api/v1/runs/{id}/findings`; `GET /api/v1/runs/{id}/manifest`; `POST /api/v1/evaluations` internal authorized CLI/operator only. Same private worker boundary as Phase 2; no new public worker port.

## Security and acceptance

Rules are versioned code, not editable prompts. Findings cannot reveal suppressed cells; refusal exposes reason code only. Rule failures block evidence publication if integrity is uncertain. Test that false success cannot occur on missing/wrong hashes, incomplete run or unavailable rules.

**Handoff:** Phase 4 requires completed run, manifest, findings and policy gate result; Phase 5 uses severity and evidence links. No single opaque credibility score; show a set of independently interpretable evidence checks.
