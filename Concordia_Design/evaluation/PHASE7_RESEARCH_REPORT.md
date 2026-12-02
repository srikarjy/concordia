# Concordia Phase 7 Research and Engineering Validation Report

## Abstract

This report evaluates the reproducibility and scientific guardrails of Concordia's CPU-first observational multi-omics workbench. A frozen protocol was executed on the existing six-row synthetic fixture across five fixed seeds and four modality-availability conditions. The experiment is an engineering validation package, not biological validation: no real public dataset was selected because the reviewed candidates did not yet provide a verified, minimal, aligned derived-feature package within the approved scope.

## Introduction

Concordia studies whether a modality-adaptive gated linear method can operate when derived omics modalities are unavailable. The software keeps missingness masks, calibration fields, credibility findings, provenance, and artifact hashes explicit across the API, web workbench, SDK, CLI, and read-only MCP server.

## Related Work

The implementation is intentionally limited to registered linear methods and explicit data-quality controls. Public repository candidates were reviewed, including the NCI Proteomic Data Commons (PDC), LinkedOmics TCGA-STAD, GEO, and a multi-omics dataset record found through Dataverse. These sources require a separate provenance, licensing, sample-alignment, and data-minimization review before use as a confirmatory evaluation dataset. This report therefore makes no biological or novelty claim.

## Research Question

Can a CPU-efficient modality-adaptive fusion model maintain useful predictive performance and calibration when one or more omics modalities are missing?

The Phase 7 result is inconclusive for this question because the only executed evaluation uses six synthetic rows. The protocol and results are preserved so that a future approved dataset can be evaluated without changing the predeclared analysis plan.

## Dataset and Methods

The executed corpus is `tests/fixtures/phase6_synthetic.csv`, a six-row synthetic multi-omics fixture with RNA, protein, cohort, and binary target fields. Its SHA-256 is recorded in `results/phase7-synthetic.json`. No direct identifiers, raw sequences, pathogens, interventions, or clinical records are used.

The evaluated registered methods are:

- `cohort_summary_v1`, descriptive only and not treated as a predictive competitor.
- `complete_modality_logistic_v1`, a complete-case predictor.
- `modality_adaptive_gated_linear_v1`, the existing missingness-aware registered method.
- A single-RNA exploratory invocation of the adaptive method.

The majority-class result is reported by the registered backend as the simple predictive baseline. All methods use the same workflow fixture and cohort-level split implementation.

## Evaluation Protocol

The frozen protocol is `Concordia_Design/evaluation/phase7-protocol.json`, protocol hash `a690c898633cbf38466f5d2d55bc52c1e57c4774dd2e94a053ac0838f3662cf7`. It defines five seeds (17, 23, 31, 47, 59), a 60/20/20 cohort split, observed masks, fixed simulated protein-missing, RNA-missing, and both-missing conditions, accuracy as the primary metric, Brier score and ECE as calibration metrics, and descriptive runtime and process-level peak RSS. There are no inferential p-values because the fixture has only six rows and two held-out rows per split.

## Baseline Comparisons

Across the five seeds in the observed condition, adaptive accuracy had mean 0.50 with range 0.00–1.00. The complete-case logistic method also had mean accuracy 0.50 over four estimable runs; one run was not estimable. The majority baseline had mean accuracy 0.30 in the adaptive result records. The small sample and seed variability prevent a superiority conclusion.

The complete-case method was not estimable under simulated missingness. This is reported as unavailable, not as zero performance.

## Missing-Modality Experiments

The adaptive method's mean accuracy was 0.20 with protein missing, 0.30 with RNA missing, and 0.30 with both modalities missing. These values are descriptive outcomes on two test rows per seed and should not be interpreted as biological robustness. The fixed masks are visible in the JSON result and are not silently imputed as observed measurements.

## Calibration and Uncertainty

The backend records Brier score, ECE, calibration threshold, prediction probabilities, and held-out denominators. The result artifact preserves per-seed predictions and modality masks. No confidence interval is reported because the declared protocol treats this six-row fixture as an engineering check rather than a statistically powered biological study. Predictive uncertainty is kept separate from biological variability and credibility findings.

## Results

The reproducible output is `results/phase7-synthetic.json`; the accompanying descriptive figure is `results/phase7-synthetic-accuracy.svg`. The output contains 60 method-condition-seed records, the protocol hash, fixture hash, interpreter/platform metadata, runtime, and process-level peak memory. The adaptive method did not demonstrate consistent improvement over the simple baseline, and the result is therefore inconclusive.

## Failure Analysis

The principal limitation is the tiny synthetic fixture: held-out denominators are two rows, complete-case execution becomes unavailable when required modalities are absent, and repeated seeds vary substantially. The real-data gate remains open. No failed result was converted into a successful measurement, and no blocked credibility state was suppressed.

## Scientific Limitations

This package does not establish biological validity, generalization, causal relationships, clinical utility, or model superiority. Public repository records can contain case-linked metadata or raw/processed data combinations that require careful review; a future dataset must be approved only after derived-feature scope, alignment, reuse permission, and privacy boundaries are verified. The current evaluation is an engineering-validation report.

## Reproducibility

From a clean checkout:

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv run python scripts/run_phase7_evaluation.py
uv run python scripts/verify_evidence_bundle.py <bundle> --artifact-root .concordia/artifacts
```

The full software checks are listed in `Concordia_Design/docs/REPRODUCIBILITY.md`. The evaluation is CPU-only and does not call a paid API or external model. Runtime and memory are machine-specific; `ru_maxrss` is process-level and not an isolated allocation profile.

## Conclusion

Phase 7 provides a versioned, repeatable synthetic research package and exposes the remaining scientific-validation gap. Concordia is suitable for continued software review and future dataset onboarding, but it is not scientifically validated on real biological data.

## References

1. NCI Proteomic Data Commons, usage and data-access documentation: <https://pdc.cancer.gov/pdc-docs/usage>
2. NCI Proteomic Data Commons, example study metadata: <https://pdc.cancer.gov/pdc/study/PDC000111>
3. LinkedOmics TCGA-STAD data download page: <https://linkedomics.org/data_download/TCGA-STAD/>
4. NCBI Gene Expression Omnibus FAQ: <https://www.ncbi.nlm.nih.gov/geo/info/faq.html>
