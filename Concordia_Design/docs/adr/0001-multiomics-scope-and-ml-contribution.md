# ADR-0001: Multi-omics scope and ML contribution

**Date**: 2026-11-29  
**Status**: accepted  
**Deciders**: project owner directive for the Concordia rebuild

## Context

The design package described a narrow aggregate observational evidence workbench, while the intended product is a usable CPU-first observational multi-omics cohort analysis product. Implementing the package unchanged would omit the requested machine-learning contribution and missing-modality behavior. The product must remain distinct from existing Concordia, BioLab MCP, GlucoPulse, and CellForge work.

## Decision

Concordia will support synthetic, public, appropriately licensed, or de-identified observational cohort/sample tables containing derived multi-omics feature blocks and declared outcomes or cohort labels. The research contribution to investigate is a CPU-first modality-adaptive model that combines available modality representations using explicit availability masks and gated fusion, with calibrated predictive uncertainty and reproducible held-out evaluation.

The system remains descriptive/associational: it does not establish causation, recommend treatment, design experiments, analyze pathogens, generate biological sequences, or accept raw genomes, constructs, direct identifiers, or sensitive individual-level clinical records. The ML contribution is a hypothesis, not an established novelty claim.

## Alternatives Considered

### Alternative 1: Keep the original aggregate-only evidence scope

- **Pros**: smallest implementation and lowest data risk.
- **Cons**: does not satisfy the intended multi-omics and ML product objective.
- **Why not**: rejected for this rebuild.

### Alternative 2: Permit unrestricted biological or individual-level data

- **Pros**: broader modeling possibilities.
- **Cons**: materially increases privacy, safety, governance, and scientific validation risk.
- **Why not**: rejected; any expansion requires a separate scope review.

### Alternative 3: Use an LLM as the scientific contribution

- **Pros**: quick demonstration and broad language interaction.
- **Cons**: does not address missing modalities or calibrated multi-omics prediction and weakens scientific reproducibility.
- **Why not**: rejected; LLMs remain optional evidence-explanation adapters only.

## Consequences

### Positive

- The product has an explicit ML research question and measurable baselines.
- Missing-modality behavior and uncertainty become first-class contracts and UI states.
- CPU-first development remains feasible using small deterministic models and synthetic fixtures.

### Negative

- Phase 1–3 contracts and evaluations are broader than the original cohort-summary design.
- Multi-omics feature provenance, modality schemas, calibration splits, and leakage checks require additional implementation.
- Scientific novelty remains unproven until a preregistered related-work and held-out evaluation is completed.

### Risks

- Small or synthetic datasets may not support meaningful biological claims; reports must label them and preserve null/inconclusive outcomes.
- Derived omics data can still be sensitive; intake must enforce data declarations, identifiers policy, access controls, and suppression rules.
- A gated fusion implementation could be an engineering combination rather than a novel method; the research report must compare against strong fixed baselines and avoid novelty overclaiming.
