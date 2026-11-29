from __future__ import annotations

import json
from pathlib import Path

from concordia_contracts import DataCategory, ModalitySpec
from concordia_core import ConcordiaWorkflow


def main() -> None:
    workflow = ConcordiaWorkflow()
    project = workflow.create_project("Synthetic demo", "Reproducible CPU evaluation", DataCategory.SYNTHETIC_MULTIOMICS)
    modalities = [
        ModalitySpec(modality_id="rna", display_label="RNA", feature_namespace="gene", source_ref="synthetic", unit_policy="normalized", allowed_missingness="explicit_mask"),
        ModalitySpec(modality_id="protein", display_label="Protein", feature_namespace="protein", source_ref="synthetic", unit_policy="normalized", allowed_missingness="explicit_mask"),
    ]
    rows = [f"synthetic-{i},{cohort},{i % 2},{1 + i / 10},{'' if i == 3 else 0.5 + i / 20}" for i, cohort in enumerate("abcdef")]
    csv = ("sample_id,cohort,outcome,rna__gene_a,protein__protein_a\n" + "\n".join(rows)).encode()
    manifest, quality = workflow.register_dataset(project.project_id, "synthetic.csv", csv, "bundled-fixture", "test-only", modalities)
    acknowledgement = workflow.acknowledge(manifest.dataset_id, [item.warning_id for item in quality.warnings], quality.digest)
    from concordia_core.workflow import _digest

    fields = {"dataset_id": manifest.dataset_id, "quality_acknowledgement_id": acknowledgement.acknowledgement_id, "artifact_sha256": manifest.normalized_sha256, "analysis_unit": "sample", "operation_id": "modality_adaptive_gated_linear_v1", "operation_version": "1", "declared_target": "outcome", "modality_ids": ("rna", "protein"), "missing_modality_policy": "explicit_mask", "calibration_policy": "held_out", "validated_options": {"seed": 17}, "groups": (), "inclusion_criteria": "all_eligible_rows", "resource_limits": {"deadline_seconds": 60, "memory_mb": 2048}, "assumption_notes": ("Synthetic only.",)}
    from concordia_contracts import AnalysisPlan

    plan = AnalysisPlan.model_validate({"plan_id": __import__("uuid").uuid4(), "plan_hash": _digest({"schema_version": "1.0", **fields}), "state": "draft", **fields})
    workflow.create_plan(plan)
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    run = workflow.execute(plan.plan_id)
    output = Path(".concordia/synthetic-demo-report.md")
    output.parent.mkdir(exist_ok=True)
    output.write_text(run.report)
    print(json.dumps({"run_id": str(run.run.run_id), "result": run.results, "report": str(output)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
