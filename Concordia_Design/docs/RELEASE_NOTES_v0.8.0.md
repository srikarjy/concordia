# Concordia v0.8.0 release candidate notes

## Status

This is a proposed research-software release candidate, not a published release.
The integration branch must be created after PR #2 and PR #3 are merged or
otherwise integrated with authorization. No tag or GitHub release has been
created.

## Scientific purpose

Concordia is a CPU-first observational multi-omics workbench for explicit
missing-modality analysis, credibility checks, and reproducible evidence. It is
not a clinical, causal, pathogen, raw-sequence, or molecular-design system.

## Included capabilities

- React researcher workbench backed by FastAPI.
- Typed Python SDK, hierarchical CLI, and read-only MCP integration.
- Human approval, data-policy enforcement, credibility gates, and evidence
  bundles with provenance and artifact verification.
- Synthetic engineering validation and a local-only derived-feature CLL IGHV
  benchmark using pinned MOFAdata and BloodCancerMultiOmics2017 archives.
- Independent CLL audit with alignment, target-column, duplicate-ID, overlap,
  and label-permutation controls.
- Desktop/mobile Chromium Playwright and axe-core workflow coverage.

## Reproducibility and verification

The audited branch was verified with 54 Python tests, Ruff, mypy, migrations,
pip-audit, frontend unit tests, a production build, four Playwright/axe tests,
and a `concordia:v0.8.0-rc` Docker build. Fresh retrieval recreated the derived
CLL tables byte-for-byte and fresh evaluation reproduced the canonical metric
summaries after excluding environment and timing fields.

## Research findings and limitations

The CLL benchmark contains 188 labeled patients: 104 IGHV-mutated and 84
unmutated, with 126 patients having both RNA and methylation available. The
adaptive model measured AUROC 0.849 on the paired complete population and 0.724
under natural missingness. These are cohort-specific results. The audit found no
established adaptive-model superiority; the reported intervals are descriptive
patient-bootstrap summaries rather than formal population confidence intervals.
No external biological generalization or clinical utility is claimed.

## Integration and publication

The dependency-aware integration order is Phase 6 PR #2, Phase 7 PR #3,
real-data validation `d2de316`, and audit `abe0ee3`. Merging, pushing, tagging,
and publishing require explicit authorization and successful CI on the final
integrated commit.
