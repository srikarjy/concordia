# Related work and dataset audit

## CLL multi-omics candidate

The official MOFAdata package describes a 200-patient chronic lymphocytic leukemia cohort with RNA expression, DNA methylation, drug response, and somatic mutation modalities. The Muon tutorial reports 200 observations, modality-specific coverage of 136 RNA, 196 methylation, and 200 mutation observations, and explicitly demonstrates union/intersection handling for missing modalities. The BloodCancerMultiOmics2017 package provides the IGHV metadata used here: 104 mutated (`M`), 84 unmutated (`U`), and 12 missing among 200 CLL patients. The benchmark excludes drug response and mutation features; only RNA, methylation, and independently stored IGHV status are eligible.

Sources: [MOFAdata](https://github.com/bioFAM/MOFAdata), [Muon CLL tutorial](https://muon.scverse.org/latest/tutorials/CLL.html), [BloodCancerMultiOmics2017](https://bioconductor.org/packages/release/data/experiment/html/BloodCancerMultiOmics2017.html), and Dietrich et al., JCI 2018, DOI `10.1172/JCI93801`.

Admission observations:

- 200 CLL patients in the public processed package; 188 have a non-missing IGHV label.
- Class counts among labeled patients: 104 mutated, 84 unmutated.
- RNA availability: 136/200 in MOFAdata; methylation availability: 196/200.
- Stable sample identifiers align across the two matrices and the IGHV metadata in the local read-only inspection.
- Drug response and mutation predictors are excluded to avoid outcome proxies and to remain within the approved observational derived-feature scope.
- Source package metadata report LGPL-3/LGPL (>=3); raw EGA accession `EGAS0000100174` is not retrieved. The derived benchmark is generated locally from pinned package archives, not committed.
- Admission is conditional on the versioned retrieval checksum and local leakage checks. It is not a claim that the underlying raw EGA record is freely redistributable.

## Methods and baselines

| Reference | Scientific task | Missing-modality handling | Evaluation / baselines | CPU feasibility | Relation to Concordia |
|---|---|---|---|---|---|
| MOFA / MOFA2 | Unsupervised multi-omics factor analysis and downstream interpretation | Union/intersection support in the CLL examples; factors can be used for imputation | Factor quality, variance explained, downstream analyses; not a direct classifier benchmark | Yes for the CLL-scale example | Optional representation baseline, never compared directly to classification accuracy |
| Muon CLL tutorial | Multi-omics data assembly and factor analysis | Explicit `union` or `intersection` sample handling | Demonstration/tutorial, not a pre-registered predictive comparison | Yes for the packaged matrices | Informs alignment and natural missingness handling |
| DeepIMV | Missing-view multi-view classification | Learns marginal/joint representations and view-specific predictors | Held-out comparisons against multiple multi-view baselines | Not selected; neural checkpoint burden exceeds this CPU baseline goal | Relevant missing-view literature, not reimplemented without a fair budget |
| MIMIR | Missing-modality and missing-value imputation | Fixed masks, MCAR/MNAR scenarios, held-out reconstruction | MOFA+, SoftImpute, KNN, and translation baselines | Not selected; focuses on reconstruction and requires PyTorch/checkpoints | Different target: imputation rather than IGHV classification |
| scMultiBench | Single-cell multi-omics integration benchmarking | Benchmark-specific modality and task conditions | Broad integration benchmark | Not selected for patient-level CLL task | Warns against treating cells as independent biological replicates |
| Concordia majority | Supervised sanity baseline | No modality information | Majority prediction on identical patient folds | Yes | Minimum floor |
| Concordia logistic baselines | Supervised IGHV classification | RNA-only, methylation-only, concatenated, mask-indicator, complete-case | Same patient folds and training-only preprocessing | Yes | Strong interpretable CPU baselines |
| Concordia adaptive gated linear | Missing-modality-aware classification | Explicit masks and modality gates | Same folds, seeds, metrics, and resource budget | Yes | Registered method under test; no novelty claim |

## Limitations and genuine distinction

These references establish that multi-omics factorization, union/intersection alignment, missing-view prediction, and simple baselines are established ideas. Concordia's genuine contribution in this repository is integration discipline: explicit server-side approval, missingness disclosure, credibility gates, provenance, and verified evidence around a CPU evaluation. That workflow is not evidence of a new model or superior scientific performance.

The real-data evaluation is admissible only while the retrieval manifest, preprocessing checks, target leakage checks, and protocol remain satisfied. If a future source or target review fails, the benchmark must be reported as rejected or inconclusive.
