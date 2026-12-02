# Optional external foundation-model references: CellGemma and NVIDIA BioNeMo

**Status:** experimental metadata-only preflight on branch `experiment/cellgemma-bionemo-preflight`. Neither provider has been executed from Concordia. This is **not** a Phase 4 release or a validated biological integration.

## Why this is isolated

Concordia's accepted ADR-0001 restricts the core to CPU-first **observational** cohort/sample derived multi-omics features, explicit missing-modality masks, reproducible evaluation, and no intervention or raw sequence processing. CellGemma is a **perturbation-conditioned** single-cell expression model. NVIDIA BioNeMo's Evo 2 NIM operates on raw DNA; Boltz2 NIM predicts molecular structure/binding. Those tasks must not be silently inserted into Concordia's analysis registry or treated as equivalent models.

The core continues to run exactly as before without network, GPU, credentials, model weights, or API subscriptions.

## Implemented experiment

- `concordia_core.external_models.external_model_capabilities()` lists supported references, their task/modality and **disabled** execution status.
- `GET /api/v1/capabilities` exposes the entries, under the existing local token requirement.
- `ExternalBenchmarkCitation` accepts only bounded, finite **public aggregate benchmark metadata**, including the exact source URL, SHA-256 of source bytes, model revision, metric/units and CellGemma decoder identity.
- `reference_record()` marks imports as `external_reference_only`, `inference_executed=false`, `source_verified_independently=false`, and `core_analysis_eligible=false`. A caller-supplied checksum is **not** independent verification. This API does not ingest experiments, perturbations, raw profiles, model checkpoints, or GPU outputs.
- Tests cover the normal metadata boundary, invalid hashes, non-HTTPS citation URLs, nonfinite values, unspecified CellGemma decoders, extra fields, and unsupported model identities.

### CellGemma specifics

The official model is `google/cellgemma-e4b` on Hugging Face. It is a **non-conversational** model generating ranked residual differentially expressed genes. Numerical gene expression reconstruction requires a dataset-specific **ExpressionDecoder** and appropriate baseline/control expression, preprocessing and perturbation context. A CellGemma checkpoint cannot be used as a Phase 4 conversational explanation model. The model card explicitly lists decoders for datasets including Tahoe, L1000, EmeraldBay, SciPlex, Norman and Nadig/Replogle. Do not treat its published benchmark rows as new Concordia experiments.

- Model card: https://huggingface.co/google/cellgemma-e4b
- Official description: https://deepmind.google/models/gemma/cellgemma/

### NVIDIA BioNeMo specifics

The applicable NVIDIA tool skill was reviewed. Evo 2 hosted generation and local forward passes have different supported endpoints; **do not** invent a hosted forward API. Local Evo 2 NIM needs supported FP8 NVIDIA hardware, while the user has no NVIDIA GPU. Its raw DNA input and generation lie outside ADR-0001. Boltz2's protein structure/binding workflows are also outside the observational core.

- NVIDIA BioNeMo documentation: https://docs.nvidia.com/nim/bionemo/

## Future acceptance before real model execution

1. Propose a separate ADR explicitly defining a **new perturbation benchmark workspace**, scientifically separate from observational cohort prediction. Include licenses, privacy/data policies, reference data and evaluation estimands.
2. Pin verified model/decoder revisions, real source files, input/normalization contracts, bounded dataset sizes, and per-task baseline metrics. Never fabricate metrics.
3. Only then implement isolated provider adapters with keys held outside the repo, no model execution by default, no unreviewed external upload, timeouts/rate limits, resource budgets and recorded failure states.
4. Verify predictions independently on permitted public datasets, with baselines, split audit, target/outcome leakage checks, subgroup and calibration analysis, plus CPU/GPU/hosted cost evidence.
5. Retain mandatory deterministic Phase 4 evidence export and no-network reporting. External references cannot override credibility blocks, approvals, or scientific conclusions.

**Do not merge this experimental compatibility branch into Phase 4 without owner review of the scope boundary.**
