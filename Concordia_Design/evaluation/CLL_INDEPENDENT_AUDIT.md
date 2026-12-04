# CLL independent scientific audit

## Executive summary

The committed CLL benchmark is reproducible from the pinned processed package
archives and its fold-local preprocessing is auditable. The derived tables
recreated in a clean temporary directory were byte-identical to the local
inputs, and a fresh evaluator run reproduced every committed metric summary
byte-for-byte after excluding environment and runtime fields.

This does not establish model superiority or biological generalization. The
adaptive method is a registered mask-aware linear model, and its complete-case
AUROC is identical to the concatenated and complete-case baselines in the
committed evaluation. The reported intervals are useful descriptive patient
bootstrap intervals, but are not formal confidence intervals for an independent
biological population.

## Dataset admission and provenance

The benchmark uses the CLL processed matrices from `MOFAdata_1.28.0` and IGHV
metadata from `BloodCancerMultiOmics2017_1.34.0`. Archive SHA-256 values are
recorded in `cll-admission-manifest.json`; raw EGA material was not retrieved or
redistributed. RNA and methylation are included. Drugs and mutation-derived
predictors are excluded from the benchmark.

The admission verdict is **PASS for a local derived-feature benchmark** and
**PARTIAL for a distributable public benchmark** because package metadata and
raw-source redistribution rights are not equivalent. The local-only boundary
must remain explicit.

## Patient and modality accounting

| Quantity | Count |
|---|---:|
| Source CLL records | 200 |
| IGHV-labeled patients | 188 |
| IGHV-mutated (M) | 104 |
| IGHV-unmutated (U) | 84 |
| Missing IGHV labels excluded | 12 |
| RNA available | 127 |
| Methylation available | 184 |
| Both modalities available | 126 |

The natural-missingness evaluation uses all 188 labeled patients. Simulated
missingness comparisons use the same 126-patient paired population. The exact
input hashes and accounting are in
`evaluation/results/cll-independent-audit.json`.

## IGHV label provenance

IGHV status is taken from the published patient metadata field and encoded as
M=1 and U=0. The evaluator excludes missing labels. Drug response and mutation
tables are not predictors. No direct identifiers are ingested beyond stable
package sample IDs.

## Leakage checks

| Check | Verdict | Evidence |
|---|---|---|
| Stable modality/sample alignment | PASS | Reader rejects duplicate IDs and mismatched ordered IDs |
| Target-like feature headers | PASS | Reader rejects headers matching IGHV/outcome/label/target/status |
| Fold-local feature selection | PASS | Top-64 variance selection uses training rows only |
| Fold-local normalization | PASS | Training means/SDs transform held-out rows |
| Training/test overlap guard | PASS | `_assert_disjoint_ids` negative control |
| Duplicate patient IDs | PASS | Reader and alignment negative controls |
| Scrambled ID alignment | PASS | Alignment negative control |
| Shuffled outcome control | PASS, limited | 100 metric-level permutations had mean AUROC 0.498; this is not a refit-permutation proof |
| Hidden value-level row permutation | NOT VERIFIED | Aggregated derived tables cannot detect a value permutation that preserves IDs without source anchors |

The executable negative controls are in `tests/test_real_data_evaluation.py`.

## Model implementation audit

The adaptive method receives one fold-local score per modality plus two
availability indicators and fits the same regularized logistic optimizer used by
the other predictive methods. It is therefore adaptive to availability masks,
but it is not evidence of a separately learned nonlinear gate.

On the complete 126-patient population, the following methods have identical
mean AUROC (`0.8486268582`) in the committed artifact:

- `complete_case_logistic_v1`
- `concatenated_logistic_v1`
- `concatenated_mask_indicators_v1`
- `modality_adaptive_gated_linear_v1`

This equality is mathematically plausible because availability indicators are
constant on the complete population. It means the benchmark does not show an
adaptive benefit in that condition.

## Statistical-methodology audit

The unit is the patient. Five stratified five-fold partitions are repeated at
five fixed seeds. Feature selection and normalization are fold-local; no
post-hoc calibration tuning is performed. Repeated folds and seeds are not
independent biological replicates.

The artifact’s intervals are formed by bootstrapping pooled out-of-fold patient
predictions separately for each seed and averaging the interval endpoints. This
is a transparent descriptive uncertainty summary, but it is not a formal
confidence interval for an independently sampled cohort, and averaging interval
endpoints does not provide a standard coverage guarantee. Verdict: **PARTIAL**.

## Baseline fairness and measured results

Complete-population mean AUROC values are:

| Method | Mean AUROC | Descriptive interval |
|---|---:|---:|
| Majority | 0.500 | [0.500, 0.500] |
| Methylation-only | 0.563 | [0.461, 0.661] |
| RNA-only | 0.852 | [0.780, 0.916] |
| Concatenated | 0.849 | [0.777, 0.913] |
| Complete-case | 0.849 | [0.777, 0.913] |
| Adaptive gated linear | 0.849 | [0.777, 0.913] |

Natural missingness across 188 patients gives adaptive AUROC `0.724`
(`[0.642, 0.798]`, descriptive interval). Under paired simulated missingness,
adaptive AUROC is `0.563` with RNA missing, `0.852` with methylation missing,
and `0.500` with both missing. These values show graceful dependence on the
remaining informative modality, not an advantage over the corresponding
single-modality baseline.

Models that cannot operate under a condition are recorded as
`not_estimable`, not as zero performance.

## Independent reproduction

The following audit was performed in a temporary directory using the documented
retrieval script and pinned local archives:

1. Rebuilt the processed RNA, methylation, and metadata tables with `Rscript`.
2. Confirmed all three derived tables were byte-identical to the existing local inputs.
3. Reran the evaluator with `CONCORDIA_CLL_DATA_DIR` and temporary output paths.
4. Compared canonicalized metric summaries, excluding platform and timing fields.

Result: **NUMERICALLY REPRODUCIBLE WITH THE SAME IMPLEMENTATION**. A separate
independent reimplementation of the estimators was not performed, so this is
not a fully independent software replication.

## Browser and engineering verification

The real Chromium suite against an isolated Uvicorn FastAPI server and Vite
frontend passed 4 tests: desktop workflow, desktop invalid upload, mobile
workflow, and mobile invalid upload. The workflow covers project creation,
upload, quality acknowledgement, human approval, execution, results, evidence
export, keyboard interaction, and axe-core scans. The CI workflow runs the same
browser suite after installing Chromium.

The full local verification also passed:

- `uv run pytest -q`: 54 passed after audit checks
- Ruff: passed
- mypy: passed
- Alembic upgrade/current: passed, `0003_evidence_fts (head)`
- pip-audit: no known vulnerabilities
- frontend Vitest: 2 passed
- frontend production build: passed
- Playwright/axe: 4 passed
- Docker build `concordia:cll-audit`: passed

## Audit matrix and release readiness

| Area | Status | Limitation |
|---|---|---|
| Source checksums and local reconstruction | PASS | Raw EGA source not redistributed |
| Patient/modality accounting | PASS | Cohort-specific |
| Leakage controls | PARTIAL | No source-level anchor for detecting ID-preserving value swaps |
| Model identity and mask behavior | PASS | Adaptive method remains linear and registered |
| Baseline fairness | PASS | Same folds and information boundaries within conditions |
| Interval interpretation | PARTIAL | Descriptive bootstrap, not formal population CI |
| Independent software reimplementation | NOT VERIFIED | Reproduction reruns the same evaluator |
| Browser workflow and accessibility | PASS locally | Hosted CI result still requires GitHub execution |
| Biological generalization | NOT VERIFIED | No external cohort |
| Stable scientific release | NOT READY | Findings remain cohort-specific and non-superiority |

## Conclusion

The existing numerical results are reproducible and the primary fold-local
preprocessing controls are present. The evidence supports a narrow statement:
the registered linear model produces useful cohort-specific predictions when RNA
is available and degrades when informative modalities are absent. It does not
support a claim that modality-adaptive gated fusion improves prediction over
stronger simple baselines, nor a claim of biological generalization or clinical
utility.
