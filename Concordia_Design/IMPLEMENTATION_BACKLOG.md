# First implementation backlog and owner review

| Ticket | Depends on | Deliverable | Acceptance evidence |
|---|---|---|---|
| P0-01 | scope approved | ADRs, repo tree, lockfiles | clean native bootstrap |
| P0-02 | P0-01 | Pydantic contracts, OpenAPI fixtures | schema tests |
| P0-03 | P0-02 | metadata + artifact adapters | migrations and integrity test |
| P0-04 | P0-03 | synthetic example, health routes, CI | green verified workflow |
| P1-01 | P0 gate | project + intake endpoint | valid/invalid fixture tests |
| P1-02 | P1-01 | QC and acknowledgement | quality gates + owner access |
| P2-01 | P1 gate | method registry + plan preview/approval | unit cases and state validation |
| P2-02 | P2-01 | worker queue + job results | timeout/cancel/repro tests |
| P3-01 | P2 gate | findings and checks | seeded fault suite |
| P3-02 | P3-01 | frozen evaluation harness | protocol + measured baseline |
| P4-01 | P3 gate | export bundle + template | hash and report fidelity |
| P4-02 | P4-01 | optional text explanation | benchmark and fallback |
| P5-01 | P1–P4 gates | guided UI and charts | end-to-end synthetic flow |
| P6-01 | P4–P5 gates | CLI + read-only MCP | authorized client tests |
| P7-01 | MVP/full gates | release and research package | acceptance evidence + notes |

## Proposed owner decisions

- Scope: retrospective noninfectious human observational cohort/sample tables with derived multi-omics feature blocks; aggregate data remains permitted, CPU-only. Keep others out of launch.
- Choose a single representative use case and initial fixture before designing many methods. Recommended: synthetic observational multi-omics cohort table with explicit modality blocks, missing-modality masks, leakage traps, quality metadata and calibrated uncertainty targets.
- Define the first registered ML method as a small CPU baseline plus modality-adaptive gated fusion; treat novelty as an evaluation hypothesis until related-work review and held-out results support a claim.
- Implement template-first, then evaluate LLM incrementally. A small model is not a prerequisite for shipping.
- Make local demo flawless before hosted demo; publish evidence of actual test results rather than architecture claims.
- Do not claim scientific novelty without a systematic related-work review. A useful engineering product can ship even if empirical novelty is inconclusive.

## Recommended first demonstration

In a short portfolio video: import a synthetic multi-omics cohort table → show explicit missingness warning → plan review → run → show interval/limitations → inspect provenance → export → retrieve an approved summary via MCP (if tested). Show tests, hardware runtime and failure handling; distinguish planned and measured capabilities.
