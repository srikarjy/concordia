# Scientific scope and research plan

## Problem

Scientists need to understand whether a reported observational association remains credible when information is incomplete, cohort composition differs, or analysis choices change. Existing statistical libraries, provenance systems, reporting checklists and visualization tools solve pieces of this problem; a new integrated product is not automatically scientific novelty. Concordia investigates a measurable reliability and usability contribution under CPU and data-access limits.

## Boundaries

Accept synthetic and appropriately licensed, de-identified or aggregate public human noninfectious observational tables containing derived multi-omics feature blocks, declared modality metadata, cohort/sample labels and permitted outcomes. MVP may use cohort/sample-level rows only when they contain no direct identifiers or sensitive individual-level clinical records. Reject raw genomes, biological sequences, constructs, interventions, molecular engineering, pathogenic-agent datasets, treatment recommendations, experimental protocols, arbitrary user code and reidentification requests. No claims that an observed correlation establishes causation. A richer data modality requires a separate review and versioned scope amendment. Do not treat a model as a scientific authority.

## Research questions and hypotheses

1. Does a modality-adaptive representation with explicit availability masks preserve predictive performance and calibration when one or more omics modalities are missing, compared with fixed single- and complete-modality CPU baselines?
2. Does a structured preflight, leakage check, calibration report and provenance check flag seeded data-quality and reporting faults more consistently than an unstructured notebook walkthrough?
3. Does explicit missingness and calibrated uncertainty reporting reduce overconfident conclusions while keeping the workflow reproducible and practical on CPU?

Pre-register the primary ML outcomes (held-out performance, calibration error/coverage where applicable, and degradation under each missing-modality pattern), the primary credibility outcome (fault-detection precision/recall on a labeled set), secondary outcomes (unsupported-claim rate; time-to-audit; runtime and memory), comparison methods, leakage controls, exclusion criteria, data license, and stopping rule before seeing held-out results. Use fixed-seed synthetic multi-omics cases with known missingness and leakage faults plus an independently reviewed public non-sensitive derived-feature example. No claim of clinical utility, causal validity, or population generalizability.

## Experimental design

| Comparator | Purpose |
|---|---|
| Manual notebook + checklist | Realistic workflow baseline |
| Simple deterministic QC script | Tests whether integration adds value |
| Concordia without interpretation layer | Isolates contribution of evidence checks |
| Concordia + optional grounded explanation | Measures report usability without altering statistics |
| Complete-modality baseline | Measures performance when all declared modalities are present |
| Single-modality and mask-aware baselines | Measures whether adaptation adds value under missing modalities |

Use held-out synthetic fixtures with fixed seeds; independently label expected quality issues; separate development from held-out evaluation. Report counts and confidence intervals where appropriate, failure cases, runtime distribution, RAM, hardware and dependency versions. For user studies, obtain appropriate ethics approval/consent if required before recruiting participants. Treat small samples as exploratory. Avoid adaptive selection of favorable metrics; report inconclusive/null results honestly.

## Evidence products

- Pre-registered protocol and frozen synthetic-case manifest.
- Reproducible run manifest, tables, plot specifications and evidence ledger.
- Fault-detection results, usability rubric, ablations, CPU profiling, and limitations.
- Research paper outline: motivation, related work, hypothesis, protocol, results, limitations, reproducibility/availability.

## Related work starting points (not a novelty audit)

- Ruddle, 2026, *A visual analytic method to investigate patterns and structures of missing data*, PLOS ONE, DOI [10.1371/journal.pone.0355400](https://doi.org/10.1371/journal.pone.0355400), directly relevant to quality visualization; compare integration and evaluation rather than claiming missingness visualization is new.
- Open-source overlap: [vizdataquality](https://github.com/royruddle/vizdataquality), [Great Expectations](https://github.com/great-expectations/great_expectations), [Frictionless](https://github.com/frictionlessdata/frictionless-py), [RO-Crate](https://www.researchobject.org/ro-crate/). Conduct a separate systematic literature and competing-product review before committing to novelty claims.

