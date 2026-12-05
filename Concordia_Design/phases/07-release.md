# Phase 7 — Release, benchmark and research package

**Entry:** accepted phase gates 0–6 or explicitly scoped MVP gates 0–5. **Exit:** reproducible, documented local release; hosted demo optional and synthetic-only.

1. Freeze dependency locks, container digests, schemas, synthetic fixtures, benchmark protocol and exact test hardware. Tag release and publish changelog and license inventory.
2. Execute frozen held-out evaluation; report baseline comparison, confidence/uncertainty where supported, faults missed, timing, RAM, failures and limitations. Do not modify benchmarks to hide regressions.
3. Run functional, contract, authorization, data isolation, privacy, dependency and backup/restore tests. Release is blocked for unresolved high-impact security or integrity defects.
4. Package Docker Compose and native CPU run instructions (Apple Silicon supported only after verified test); include sample data and reproducible example command workflow.
5. Publish research artifact: protocol, synthetic evaluation corpus, versioned analysis results, data availability statement and paper outline. Optional hosted demo uses only synthetic aggregate data with rate limits and monitored cost.
6. Add release operations: metrics (run durations, counts, failure reasons), structured logs without data, documented incident contact, rollback, retention and recovery drill. Never promise compliance without independent audit.

**Stack:** GitHub Actions, Docker/Compose, pytest, Playwright, Ruff, mypy, dependency audit/SBOM tools (pip-audit, CycloneDX, Trivy), OpenTelemetry, structured logs, optional Prometheus/Grafana. Hosted deployment uses TLS boundary and private network.

**Acceptance:** a clean checkout can run the synthetic workflow without GPU; all artifact hashes validate; reproducibility test passed; documented client compatibility; defect/benchmark outcomes recorded; release notes distinguish validated from planned claims.

## Phase 7 implementation record

The original Phase 7 branch froze a synthetic engineering-validation protocol and recorded its exact fixture/protocol hashes, 60 method-condition-seed records, a deterministic SVG summary, a research report, reproducibility instructions, release notes, and explicit limitations. The follow-on `research/real-data-validation` branch admits a local-only CLL IGHV benchmark from pinned public processed packages, adds fold-local preprocessing and missing-modality evaluation, and adds real-browser Playwright/axe coverage. The benchmark remains cohort-specific and does not establish biological generalization or model superiority; the release recommendation remains a prerelease research package rather than `v1.0.0`.
