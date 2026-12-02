# ADR-0003: Phase 2 durable analysis runtime

**Date**: 2026-11-29
**Status**: accepted
**Deciders**: project owner directive for Phase 2

**Supersedes**: the Phase 1 analysis-plan/run boundary in ADR-0002; ADR-0002 remains the historical Phase 1 decision.

## Context

Phase 2 requires an eligible immutable dataset to move through plan preview, human approval, bounded CPU execution, durable results, and a reproducible run manifest. ADR-0002 intentionally kept analysis plans and runs in memory while defining the Phase 1 local boundary. That Phase 1 limitation conflicts with the Phase 2 exit criteria and the handoff contract in `architecture/WORKFLOW.md`.

## Decision

For Phase 2, SQLite remains the local durable metadata store and the existing managed filesystem artifact store holds result and manifest bytes. Plans are persisted before approval, approved plans are immutable, and run records/results/manifests are persisted before a run is reported published. Execution stays CPU-first and bounded by the local worker contract; no hosted queue, GPU, external URL, credentials, or later-phase credibility/evidence service is introduced.

The method registry is the only execution authority. User and model input can select a registered method ID and validated options, but cannot supply formulas, code, SQL, URLs, or arbitrary estimators. Missing-modality masks are carried into both the complete-modality baseline and the mask-aware gated method, with explicit not-estimable results when required inputs are absent.

## Alternatives Considered

### Alternative 1: Keep plans and runs in memory

- **Pros**: smallest code change and fast local execution.
- **Cons**: violates Phase 2 restart and reproducibility requirements; a process restart loses the run record.
- **Why not**: this is the Phase 1 boundary recorded in ADR-0002, not the Phase 2 exit contract.

### Alternative 2: Add Redis/Celery or a hosted job service

- **Pros**: supports distributed execution and durable queue leases.
- **Cons**: adds network, deployment, and operational scope before the CPU-first local workflow is validated.
- **Why not**: deferred until a later release/load requirement.

### Alternative 3: Allow user-provided formulas or models

- **Pros**: broadens exploratory analysis.
- **Cons**: breaks reproducibility and introduces code execution, scope, and resource risks.
- **Why not**: rejected by the Phase 2 safety contract.

## Consequences

### Positive

- A fresh local API process can recover approved plans, published runs, result artifacts, and manifests.
- Results have a stable input digest, plan hash, method version, split/calibration metadata, runtime, and resource evidence.
- The multi-omics hypothesis can be compared with a fixed CPU baseline without claiming novelty or superiority.

### Negative

- SQLite remains single-writer local infrastructure and is not a hosted multi-user job queue.
- Cancellation is cooperative and bounded to the local execution lifecycle; hard-kill recovery and distributed leases remain later work.
- Runtime and memory measurements are machine-specific and are not biological validation.

### Risks

- A crash between artifact publication and metadata publication can leave an orphaned artifact; recovery must never report an unpersisted run as published.
- Small synthetic fixtures can make calibration and model comparisons unstable; reports must preserve limitations and avoid superiority claims.
