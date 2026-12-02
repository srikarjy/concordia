from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from concordia_contracts import AnalysisPlan, DataCategory, ModalitySpec
from concordia_core import REGISTERED_METHODS, ConcordiaWorkflow, WorkflowError
from concordia_core.workflow import _digest
from concordia_storage import SQLiteIngestionRepository


def _modalities() -> list[ModalitySpec]:
    return [
        ModalitySpec(
            modality_id="rna", display_label="RNA", feature_namespace="gene", source_ref="fixture",
            unit_policy="normalized", allowed_missingness="explicit_mask",
        ),
        ModalitySpec(
            modality_id="protein", display_label="Protein", feature_namespace="protein", source_ref="fixture",
            unit_policy="normalized", allowed_missingness="explicit_mask",
        ),
    ]


def _csv(missing: bool = True) -> bytes:
    protein_6 = "" if missing else "6.0"
    return (
        "sample_id,cohort,outcome,rna__g1,protein__p1\n"
        "s1,a,0,1.0,1.0\ns2,a,1,2.0,2.0\n"
        "s3,b,0,3.0,3.0\ns4,b,1,4.0,4.0\n"
        f"s5,c,0,5.0,5.0\ns6,c,1,6.0,{protein_6}\n"
    ).encode()


def _setup(tmp_path: Path, missing: bool = True) -> tuple[ConcordiaWorkflow, AnalysisPlan]:
    repository = SQLiteIngestionRepository(tmp_path / "metadata.sqlite3", tmp_path / "artifacts")
    workflow = ConcordiaWorkflow(repository)
    project = workflow.create_project("phase2", "analysis", DataCategory.SYNTHETIC_MULTIOMICS)
    manifest, quality = workflow.register_dataset(
        project.project_id, "cohort.csv", _csv(missing), "fixture", "CC0", _modalities(), "text/csv"
    )
    acknowledgement = workflow.acknowledge(
        manifest.dataset_id, [warning.warning_id for warning in quality.warnings], quality.digest
    ) if quality.warnings else None
    fields = {
        "dataset_id": manifest.dataset_id,
        "quality_acknowledgement_id": acknowledgement.acknowledgement_id if acknowledgement else quality.quality_report_id,
        "artifact_sha256": manifest.normalized_sha256,
        "analysis_unit": "sample",
        "operation_id": "modality_adaptive_gated_linear_v1",
        "operation_version": "1",
        "declared_target": "outcome",
        "modality_ids": ("rna", "protein"),
        "missing_modality_policy": "explicit_mask",
        "calibration_policy": "held_out",
        "validated_options": {"seed": 17},
        "groups": (),
        "inclusion_criteria": "all_eligible_rows",
        "resource_limits": {"deadline_seconds": 60, "memory_mb": 2048},
        "assumption_notes": ("Synthetic held-out cohort evaluation only.",),
    }
    plan = AnalysisPlan(plan_id=uuid4(), plan_hash=_digest({"schema_version": "1.0", **fields}), state="draft", **fields)
    workflow.create_plan(plan)
    return workflow, plan


def test_registry_contains_adr_aligned_multomics_methods() -> None:
    assert "modality_adaptive_gated_linear_v1" in REGISTERED_METHODS
    assert "complete_modality_logistic_v1" in REGISTERED_METHODS
    assert "cohort_summary_v1" in REGISTERED_METHODS


def test_plan_approval_freezes_plan_and_unknown_methods_are_rejected(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path)
    approved = workflow.approve_plan(plan.plan_id, plan.plan_hash)
    assert approved.state == "approved"
    with pytest.raises(WorkflowError, match="only draft"):
        workflow.approve_plan(plan.plan_id, plan.plan_hash)
    unknown = plan.model_copy(update={"plan_id": uuid4(), "operation_id": "user_formula_v1"})
    with pytest.raises(WorkflowError, match="not registered"):
        workflow.create_plan(unknown)


def test_multomics_run_has_masks_typed_rows_and_traceable_manifest(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path)
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    state = workflow.execute(plan.plan_id)
    assert state.run.status == "published"
    assert state.manifest is not None
    assert state.manifest.input_sha256 == workflow.datasets[plan.dataset_id].manifest.normalized_sha256
    assert state.manifest.plan_hash == plan.plan_hash
    assert state.manifest.method_id == "modality_adaptive_gated_linear_v1"
    assert state.manifest.runtime_ms >= 0
    assert state.manifest.peak_memory_kb >= 0
    assert any(prediction["modality_mask"]["protein"] == 0 for prediction in state.results["predictions"])
    assert state.results["result_rows"]
    assert all(row["method_id"] == plan.operation_id for row in state.results["result_rows"])
    assert "not evidence of superiority" in " ".join(state.manifest.limitations)


def test_deterministic_rerun_matches_computed_outputs(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path, missing=False)
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    first = workflow.execute(plan.plan_id).results
    second = workflow.execute(plan.plan_id).results
    for result in (first, second):
        result.pop("runtime_ms", None)
        result.pop("peak_memory_kb", None)
        result.pop("result_rows", None)
    assert first == second


def test_blocked_and_hash_mismatch_cannot_run(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path)
    wrong_hash = plan.model_copy(update={"plan_id": uuid4(), "plan_hash": "0" * 64})
    with pytest.raises(WorkflowError, match="plan hash mismatch"):
        workflow.create_plan(wrong_hash)
    workflow.datasets[plan.dataset_id].quality = workflow.datasets[plan.dataset_id].quality.model_copy(update={"eligible": False})
    with pytest.raises(WorkflowError, match="quality is blocked"):
        workflow.create_plan(plan.model_copy(update={"plan_id": uuid4()}))


def test_insufficient_samples_timeout_cancellation_and_limits(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path, missing=False)
    with pytest.raises(WorkflowError, match="resource limits"):
        workflow.create_plan(plan.model_copy(update={"plan_id": uuid4(), "resource_limits": {"memory_mb": 32}}))
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    workflow.datasets[plan.dataset_id].rows = workflow.datasets[plan.dataset_id].rows[:3]
    insufficient = workflow.execute(plan.plan_id)
    assert insufficient.run.status == "failed"
    assert insufficient.run.failure_code == "INSUFFICIENT_SAMPLES"

    def rehash(candidate: AnalysisPlan) -> AnalysisPlan:
        payload = candidate.model_dump(mode="json")
        payload["plan_hash"] = _digest({k: v for k, v in payload.items() if k not in {"plan_id", "plan_hash", "state"}})
        return AnalysisPlan.model_validate(payload)

    cancel_plan = rehash(plan.model_copy(update={"plan_id": uuid4(), "validated_options": {"cancel_requested": True}}))
    workflow.create_plan(cancel_plan)
    workflow.approve_plan(cancel_plan.plan_id, cancel_plan.plan_hash)
    assert workflow.execute(cancel_plan.plan_id).run.status == "cancelled"
    timeout_workflow, timeout_base = _setup(tmp_path / "timeout", missing=False)
    timeout_plan = rehash(timeout_base.model_copy(update={"plan_id": uuid4(), "validated_options": {"timeout_seconds": 0.001}}))
    timeout_workflow.create_plan(timeout_plan)
    timeout_workflow.approve_plan(timeout_plan.plan_id, timeout_plan.plan_hash)
    assert timeout_workflow.execute(timeout_plan.plan_id).run.failure_code == "DEADLINE_EXCEEDED"


def test_idempotency_key_returns_the_original_run(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path, missing=False)
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    first = workflow.execute(plan.plan_id, idempotency_key="same-run")
    second = workflow.execute(plan.plan_id, idempotency_key="same-run")
    assert second.run.run_id == first.run.run_id


def test_restart_recovers_approved_plan_and_published_run(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path, missing=False)
    approved = workflow.approve_plan(plan.plan_id, plan.plan_hash)
    state = workflow.execute(approved.plan_id)
    reloaded = ConcordiaWorkflow(SQLiteIngestionRepository(tmp_path / "metadata.sqlite3", tmp_path / "artifacts"))
    assert reloaded.plans[plan.plan_id].state == "approved"
    recovered = reloaded.get_run(state.run.run_id)
    assert recovered.manifest is not None
    assert recovered.manifest.manifest_digest == state.manifest.manifest_digest
    assert recovered.results["predictions"] == state.results["predictions"]


def test_restart_rejects_tampered_result_artifact(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path, missing=False)
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    state = workflow.execute(plan.plan_id)
    assert state.manifest is not None and state.manifest.result_artifact_id is not None
    (tmp_path / "artifacts" / f"{state.manifest.result_artifact_id}.bin").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="artifact digest mismatch"):
        ConcordiaWorkflow(SQLiteIngestionRepository(tmp_path / "metadata.sqlite3", tmp_path / "artifacts"))


def test_cohort_summary_is_hand_checkable(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path, missing=False)
    fields = plan.model_dump(mode="json")
    fields.update({"plan_id": uuid4(), "operation_id": "cohort_summary_v1", "validated_options": {}})
    fields["plan_hash"] = _digest({k: v for k, v in fields.items() if k not in {"plan_id", "plan_hash", "state"}})
    summary = AnalysisPlan.model_validate(fields)
    workflow.create_plan(summary)
    workflow.approve_plan(summary.plan_id, summary.plan_hash)
    result = workflow.execute(summary.plan_id).results
    assert result["groups"][0]["n"] == 2
    assert result["groups"][0]["mean_outcome"] == 0.5
