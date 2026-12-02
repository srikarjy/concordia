import json
from io import BytesIO

from concordia_api.main import app
from fastapi.testclient import TestClient


def test_complete_synthetic_journey() -> None:
    headers = {"X-Concordia-Token": "local-dev-token"}
    csv = "sample_id,cohort,outcome,rna__gene_a,protein__protein_a\n" + "\n".join(
        f"synthetic-{index},{cohort},{index % 2},{1.0 + index / 10},{'' if index == 3 else 0.5 + index / 20}"
        for index, cohort in enumerate(("a", "b", "c", "d", "e", "f"))
    )
    with TestClient(app) as client:
        project = client.post(
            "/api/v1/projects",
            headers=headers,
            json={
                "name": "demo",
                "purpose": "synthetic evaluation",
                "data_category": "synthetic_multiomics",
            },
        )
        assert project.status_code == 201
        project_id = project.json()["project_id"]
        modalities = [
            {
                "modality_id": "rna",
                "display_label": "RNA",
                "feature_namespace": "gene",
                "source_ref": "fixture",
                "unit_policy": "normalized",
                "allowed_missingness": "explicit_mask",
            },
            {
                "modality_id": "protein",
                "display_label": "Protein",
                "feature_namespace": "protein",
                "source_ref": "fixture",
                "unit_policy": "normalized",
                "allowed_missingness": "explicit_mask",
            },
        ]
        uploaded = client.post(
            f"/api/v1/projects/{project_id}/datasets",
            headers=headers,
            files={"file": ("synthetic.csv", BytesIO(csv.encode()), "text/csv")},
            data={
                "source_label": "fixture",
                "license_name": "test-only",
                "modalities": json.dumps(modalities),
            },
        )
        assert uploaded.status_code == 201
        manifest = uploaded.json()
        quality = client.get(
            f"/api/v1/datasets/{manifest['dataset_id']}/quality", headers=headers
        ).json()
        acknowledged = client.post(
            f"/api/v1/datasets/{manifest['dataset_id']}/acknowledgements",
            headers=headers,
            json={
                "digest": quality["digest"],
                "warning_ids": [warning["warning_id"] for warning in quality["warnings"]],
            },
        )
        assert acknowledged.status_code == 201
        acknowledgement_id = acknowledged.json()["acknowledgement_id"]
        assert acknowledged.json()["dataset_id"] == manifest["dataset_id"]
        assert acknowledged.json()["quality_report_id"] == manifest["quality_report_id"]
        assert acknowledged.json()["quality_digest"] == quality["digest"]
        assert acknowledged.json()["warning_ids"] == [item["warning_id"] for item in quality["warnings"]]
        assert acknowledged.json()["acknowledged_at"]
        plan = client.post(
            "/api/v1/analysis-plans",
            headers=headers,
            json={
                "dataset_id": manifest["dataset_id"],
                "quality_acknowledgement_id": acknowledgement_id,
                "modality_ids": ["rna", "protein"],
            },
        )
        assert plan.status_code == 201
        approved = client.post(
            f"/api/v1/analysis-plans/{plan.json()['plan_id']}/approve",
            headers=headers,
            json={"digest": plan.json()["plan_hash"], "confirmation": True},
        )
        assert approved.status_code == 200
        run = client.post(
            "/api/v1/runs", headers={**headers, "Idempotency-Key": f"phase2-e2e-{project_id}"},
            json={"plan_id": plan.json()["plan_id"]},
        )
        assert run.status_code == 202
        run_id = run.json()["run_id"]
        result = client.get(f"/api/v1/runs/{run_id}/results", headers=headers)
        assert result.status_code == 200
        assert result.json()["method"] == "modality_adaptive_gated_linear_v1"
        manifest_response = client.get(f"/api/v1/runs/{run_id}/manifest", headers=headers)
        assert manifest_response.status_code == 200
        assert manifest_response.json()["manifest"]["plan_hash"] == plan.json()["plan_hash"]
        report = client.get(f"/api/v1/runs/{run_id}/report", headers=headers)
        assert report.status_code == 200
        assert "## Dataset and modalities" in report.text
        assert "Missingness:" in report.text
        explanation = client.post(
            f"/api/v1/runs/{run_id}/explanations", headers=headers, json={"question": "Summarize"}
        )
        assert explanation.status_code == 200
        assert explanation.json()["provider"] == "deterministic-template"
