# Real-data reproducibility

The CLL benchmark is reproduced locally without committing the public matrices:

```bash
Rscript scripts/fetch_cll_dataset.R data/real/cll
UV_CACHE_DIR=.uv-cache uv run python scripts/run_cll_evaluation.py
```

The retrieval script pins the MOFAdata and BloodCancerMultiOmics2017 package archives and verifies their expected SHA-256 values in the admission manifest. It writes RNA, methylation, and metadata TSVs under ignored `data/real/cll/`. Drugs, mutation predictors, and raw EGA records are excluded.

The evaluator checks stable sample identifiers, fits top-variance feature selection and normalization inside each training fold, records input checksums, and writes `Concordia_Design/evaluation/results/cll-real-data.json` and `cll-real-data-auroc.svg`. Floating-point results should be compared within a documented numerical tolerance across platforms; timing and process RSS are machine-specific.
