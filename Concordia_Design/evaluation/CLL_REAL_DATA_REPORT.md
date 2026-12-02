# Concordia CLL real-data validation report

## Decision

The public processed CLL cohort is admitted for a local, derived-feature benchmark of IGHV mutation status. The source archives are pinned by SHA-256 in `cll-admission-manifest.json`; raw EGA data are not retrieved or redistributed. Drugs and mutation-derived predictors are excluded. This is an observational predictive evaluation, not a clinical or causal study.

## Dataset and provenance

The benchmark combines the public `MOFAdata` CLL matrices with the `BloodCancerMultiOmics2017` patient metadata. The official Muon tutorial reports a 200-patient CLL object with RNA, methylation, drug, and mutation modalities and documents that modality coverage is incomplete. The Bioconductor package metadata identify the source study, package versions, and LGPL-3/LGPL package licenses. See [MOFAdata](https://github.com/bioFAM/MOFAdata), [Muon CLL tutorial](https://muon.scverse.org/latest/tutorials/CLL.html), [MOFAdata Bioconductor metadata](https://bioconductor.org/packages/release/data/experiment/html/MOFAdata.html), and [BloodCancerMultiOmics2017 metadata](https://bioconductor.org/packages/release/data/experiment/html/BloodCancerMultiOmics2017.html).

There are 200 CLL patients in the source metadata, with 104 IGHV-mutated, 84 IGHV-unmutated, and 12 missing labels. The benchmark retains 188 labeled patients. RNA is available for 136 source patients and methylation for 196; 126 labeled patients have both modalities. Patient identifiers align across the two processed packages. The target is the independently stored IGHV field (`M` versus `U`), not a feature column.

The raw source metadata refer to EGA accession `EGAS0000100174`. This implementation does not access raw records. The retrieval script downloads only the two pinned processed package archives, extracts RNA, methylation, and IGHV metadata, and writes ignored local TSVs. The package license does not by itself grant redistribution rights for every underlying source record; the benchmark therefore remains local-only unless separately reviewed.

## Protocol

`Concordia_Design/evaluation/cll-protocol.json` was frozen before model comparison. It declares patient-level five-fold stratified cross-validation at seeds 17, 23, 31, 47, and 59; AUROC as primary metric; balanced accuracy, Brier score, 10-bin ECE, runtime, and process RSS as secondary measurements; fixed L2=1 logistic fitting; and fold-local top-64 variance selection and normalization.

Natural missingness is evaluated on all 188 labeled patients. Paired simulated missingness uses the 126 labeled patients with both modalities available, so all methods see the same evaluation population in each simulated condition. Repeated seeds and folds are not independent biological replication. The reported intervals are descriptive 1,000-resample patient bootstrap intervals averaged across the five seed-specific out-of-fold intervals.

## Leakage and preprocessing controls

Drug response and mutation predictors are excluded because they could encode treatment or mutation information related to IGHV and are outside the approved benchmark scope. Feature selection, per-feature means, and standard deviations are fitted only on each training fold. Missing modalities remain unavailable and are represented by explicit masks; no full-dataset imputation is used. Stable sample-ID alignment is checked before evaluation, and target-like feature headers are rejected by the Concordia intake boundary.

## Baselines

The comparison includes majority class, RNA-only regularized logistic, methylation-only regularized logistic, concatenated regularized logistic, concatenated features with missingness indicators, complete-case logistic, and the registered `modality_adaptive_gated_linear_v1`. The current Concordia adaptive implementation is a linear model over modality summaries and availability masks. Consequently, the mask-indicator ablation is numerically equivalent in this release and is not presented as an independent architectural contribution.

## Results

All values below come from `results/cll-real-data.json`.

| Condition | Method | Evaluation units | Mean AUROC | Descriptive bootstrap interval |
|---|---|---:|---:|---:|
| Both modalities, paired complete population | Majority | 126 | 0.500 | [0.500, 0.500] |
| Both modalities, paired complete population | Methylation-only | 126 | 0.563 | [0.461, 0.661] |
| Both modalities, paired complete population | RNA-only | 126 | 0.852 | [0.780, 0.916] |
| Both modalities, paired complete population | Concatenated / complete-case | 126 | 0.849 | [0.777, 0.913] |
| Both modalities, paired complete population | Adaptive gated linear | 126 | 0.849 | [0.777, 0.913] |
| Natural missingness | Majority | 188 | 0.499 | [0.444, 0.555] |
| Natural missingness | Adaptive gated linear | 188 | 0.724 | [0.642, 0.798] |
| RNA missing, simulated | Adaptive gated linear | 126 | 0.563 | [0.461, 0.661] |
| Methylation missing, simulated | Adaptive gated linear | 126 | 0.852 | [0.780, 0.916] |
| Both missing, simulated | Adaptive gated linear | 126 | 0.500 | [0.500, 0.500] |

On the paired complete population, the adaptive model did not improve over concatenated or complete-case logistic and was slightly below RNA-only logistic. Under simulated RNA loss it reduced to methylation-only performance; under simulated methylation loss it retained the RNA-only result; with both modalities absent it returned the majority-level ranking. Natural missingness performance was lower than the complete paired population and has a different patient population, so the two conditions must not be interpreted as a pure missingness effect.

Calibration was measured rather than inferred. For the adaptive model, mean Brier/ECE were 0.247/0.264 on the paired complete population and 0.245/0.000 on natural missingness. The unusually low natural-missingness ECE reflects the fixed 10-bin calculation and should not be treated as evidence of calibrated biological probabilities without a larger external cohort.

## Runtime and memory

The JSON artifact records per-fold runtime and process-level `ru_maxrss` on the local CPU environment. These are engineering measurements, not hardware-independent benchmarks. The evaluator uses NumPy and Polars only; no GPU, paid API, external model, or raw sequence processing is required.

## Interpretation

The result is scientifically informative but not a success claim: on this cohort and target, RNA-only logistic is at least as strong as the adaptive model on the paired complete population, and explicit masks preserve graceful degradation when a modality is removed but do not create information when both modalities are absent. The experiment does not establish generalization beyond this CLL cohort, biological mechanism, clinical utility, causal effect, or model novelty.

## Reproduction

```bash
Rscript scripts/fetch_cll_dataset.R data/real/cll
UV_CACHE_DIR=.uv-cache uv run python scripts/run_cll_evaluation.py
```

The output and figure are versioned; the downloaded matrices and source archives are ignored. Re-run the script after verifying the source checksums in `cll-admission-manifest.json`.
