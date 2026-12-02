"""Run the Phase 6 synthetic workflow through SDK and read-only MCP paths."""

from __future__ import annotations

import json
import os
from pathlib import Path

from concordia_core.evidence import verify_evidence_bundle_file
from concordia_mcp.server import (
    get_evidence_summary,
    get_run_findings,
    get_run_results,
    get_run_status,
)
from concordia_sdk import ConcordiaClient


def main() -> None:
    fixture = Path(os.environ.get("CONCORDIA_PHASE6_FIXTURE", "tests/fixtures/phase6_synthetic.csv"))
    output = Path(os.environ.get("CONCORDIA_PHASE6_OUTPUT", ".concordia/phase6-bundle.json"))
    modalities = [
        {"modality_id": "rna", "display_label": "RNA", "feature_namespace": "gene", "source_ref": "synthetic-fixture", "unit_policy": "normalized", "allowed_missingness": "explicit_mask"},
        {"modality_id": "protein", "display_label": "Protein", "feature_namespace": "protein", "source_ref": "synthetic-fixture", "unit_policy": "normalized", "allowed_missingness": "explicit_mask"},
    ]
    inprocess = os.environ.get("CONCORDIA_INPROCESS") == "1"
    http_client = None
    if inprocess:
        from concordia_api.main import app
        from fastapi.testclient import TestClient

        http_client = TestClient(app)
    with ConcordiaClient(http_client=http_client) as client:
        project = client.create_project("Phase 6 synthetic integration", "Verify identical evidence across approved local clients")
        dataset = client.upload_dataset(project.project_id, fixture, modalities, source_label="bundled synthetic fixture", license_name="test-only")
        quality = client.quality(dataset.dataset_id)
        acknowledgement = client.acknowledge(dataset.dataset_id, quality.digest, [warning.warning_id for warning in quality.warnings])
        plan = client.create_plan(dataset_id=dataset.dataset_id, quality_acknowledgement_id=acknowledgement.acknowledgement_id, modality_ids=["rna", "protein"])
        approved = client.approve_plan(plan.plan_id, plan.plan_hash)
        run = client.start_run(approved.plan_id, idempotency_key="phase6-synthetic-run")
        results = client.results(run.run_id)
        findings = client.findings(run.run_id)
        evidence = client.evidence(run.run_id)
        report = client.report(run.run_id)
        bundle = client.export_evidence_bundle(run.run_id, output)
        verification = verify_evidence_bundle_file(bundle, Path(os.environ.get("CONCORDIA_DATA_ROOT", ".concordia")) / "artifacts")
    mcp_status = get_run_status(str(run.run_id))
    mcp_results = get_run_results(str(run.run_id))
    mcp_findings = get_run_findings(str(run.run_id))
    mcp_evidence = get_evidence_summary(str(run.run_id))
    print(json.dumps({"project_id": str(project.project_id), "dataset_id": str(dataset.dataset_id), "warnings": len(quality.warnings), "plan_id": str(approved.plan_id), "run_id": str(run.run_id), "run_status": mcp_status["status"], "result_count": len(results.result_rows), "mcp_result_count": len(mcp_results.get("result_rows", [])), "finding_count": len(findings), "mcp_finding_count": len(mcp_findings), "evidence_bundle_id": str(evidence.bundle.bundle_id) if evidence.bundle else None, "mcp_evidence_keys": sorted(mcp_evidence.keys()), "report_chars": len(report), "bundle": str(bundle), "verification": verification}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
