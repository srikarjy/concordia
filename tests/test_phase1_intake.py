from __future__ import annotations

import io

import polars as pl
import pytest
from concordia_contracts import AnalysisPlan, DataCategory, ModalitySpec
from concordia_core import ConcordiaWorkflow, ScopeViolation, WorkflowError
from concordia_core.workflow import _digest


def specs() -> list[ModalitySpec]:
    return [
        ModalitySpec(
            modality_id="rna",
            display_label="RNA",
            feature_namespace="gene",
            source_ref="fixture",
            unit_policy="declared",
            allowed_missingness="explicit_mask",
        ),
        ModalitySpec(
            modality_id="protein",
            display_label="Protein",
            feature_namespace="protein",
            source_ref="fixture",
            unit_policy="declared",
            allowed_missingness="explicit_mask",
        ),
    ]


def workflow() -> tuple[ConcordiaWorkflow, object]:
    instance = ConcordiaWorkflow()
    project = instance.create_project("intake", "test intake", DataCategory.SYNTHETIC_MULTIOMICS)
    return instance, project


def valid_csv() -> bytes:
    return (
        b"sample_id,cohort,outcome,rna__gene_a,protein__protein_a\n"
        b"s1,a,0,1.0,\n"
        b"s2,b,1,2.0,3.0\n"
        b"s3,c,0,,4.0\n"
    )


def test_valid_intake_preserves_hashes_and_explicit_missingness() -> None:
    instance, project = workflow()
    manifest, quality = instance.register_dataset(
        project.project_id, "cohort.csv", valid_csv(), "fixture", "CC0", specs(), "text/csv"
    )
    state = instance.datasets[manifest.dataset_id]
    assert manifest.original_sha256 != manifest.normalized_sha256
    assert quality.missingness_summary == {"protein": pytest.approx(1 / 3), "rna": pytest.approx(1 / 3)}
    assert state.rows[0]["missingness_mask"] == {"rna": 0, "protein": 1}


@pytest.mark.parametrize(
    ("filename", "payload", "content_type", "error_type"),
    [
        ("../cohort.csv", valid_csv(), "text/csv", WorkflowError),
        ("cohort.exe", valid_csv(), "text/csv", WorkflowError),
        ("cohort.csv", b"\xff\xfe", "text/csv", WorkflowError),
        ("cohort.csv", b"sample_id\x00,cohort,outcome,rna__gene_a,protein__protein_a", "text/csv", WorkflowError),
        ("cohort.csv", valid_csv(), "application/octet-stream", WorkflowError),
    ],
)
def test_invalid_file_boundaries_are_rejected(
    filename: str, payload: bytes, content_type: str, error_type: type[Exception]
) -> None:
    instance, project = workflow()
    with pytest.raises(error_type):
        instance.register_dataset(project.project_id, filename, payload, "fixture", "CC0", specs(), content_type)


def test_duplicate_sample_and_sensitive_columns_are_rejected() -> None:
    instance, project = workflow()
    duplicate = valid_csv().replace(b"s3,c,0,,4.0", b"s1,c,0,,4.0")
    with pytest.raises(WorkflowError, match="unique"):
        instance.register_dataset(project.project_id, "cohort.csv", duplicate, "fixture", "CC0", specs(), "text/csv")
    sensitive = valid_csv().replace(b"sample_id,", b"email,")
    with pytest.raises((WorkflowError, ScopeViolation)):
        instance.register_dataset(project.project_id, "cohort.csv", sensitive, "fixture", "CC0", specs(), "text/csv")


def test_parquet_is_supported_only_with_valid_signature_and_schema() -> None:
    buffer = io.BytesIO()
    pl.DataFrame(
        {
            "sample_id": ["s1", "s2", "s3"],
            "cohort": ["a", "b", "c"],
            "outcome": [0, 1, 0],
            "rna__gene_a": [1.0, 2.0, 3.0],
            "protein__protein_a": [None, 2.0, 3.0],
        }
    ).write_parquet(buffer)
    instance, project = workflow()
    manifest, _ = instance.register_dataset(
        project.project_id,
        "cohort.parquet",
        buffer.getvalue(),
        "fixture",
        "CC0",
        specs(),
        "application/octet-stream",
    )
    assert manifest.original_sha256
    with pytest.raises(WorkflowError, match="signature"):
        instance.register_dataset(project.project_id, "cohort.parquet", b"PAR1bad", "fixture", "CC0", specs())


def test_size_limit_and_target_leakage_are_rejected() -> None:
    instance, project = workflow()
    instance.max_upload_bytes = 4
    with pytest.raises(WorkflowError, match="20 MiB"):
        instance.register_dataset(project.project_id, "cohort.csv", valid_csv(), "fixture", "CC0", specs())
    instance.max_upload_bytes = 20 * 1024 * 1024
    leaking = valid_csv().replace(b"rna__gene_a", b"rna__outcome_score")
    with pytest.raises(WorkflowError, match="target-like"):
        instance.register_dataset(project.project_id, "cohort.csv", leaking, "fixture", "CC0", specs())


def test_schema_and_numeric_boundaries_are_rejected() -> None:
    instance, project = workflow()
    malformed = b"sample_id,cohort,outcome,rna__gene_a,protein__protein_a\ns1,a,0,1\n"
    with pytest.raises(WorkflowError, match="declared column schema"):
        instance.register_dataset(project.project_id, "cohort.csv", malformed, "fixture", "CC0", specs(), "text/csv")
    unknown = valid_csv().replace(b",protein__protein_a", b",unexpected")
    with pytest.raises(WorkflowError, match="unrecognized"):
        instance.register_dataset(project.project_id, "cohort.csv", unknown, "fixture", "CC0", specs(), "text/csv")
    non_finite = valid_csv().replace(b",1.0,", b",nan,")
    with pytest.raises(WorkflowError, match="non-finite"):
        instance.register_dataset(project.project_id, "cohort.csv", non_finite, "fixture", "CC0", specs(), "text/csv")


def test_modality_policy_and_blocked_quality_cannot_be_overridden() -> None:
    instance, project = workflow()
    rejecting = [specs()[0].model_copy(update={"allowed_missingness": "reject"}), specs()[1]]
    with pytest.raises(WorkflowError, match="not allowed"):
        instance.register_dataset(project.project_id, "cohort.csv", valid_csv(), "fixture", "CC0", rejecting, "text/csv")
    two_cohort = valid_csv().replace(b"s3,c,0,,4.0", b"s3,b,0,,4.0")
    manifest, quality = instance.register_dataset(project.project_id, "cohort.csv", two_cohort, "fixture", "CC0", specs(), "text/csv")
    acknowledgement = instance.acknowledge(manifest.dataset_id, [warning.warning_id for warning in quality.warnings], quality.digest)
    assert acknowledgement.dataset_id == manifest.dataset_id
    assert instance.datasets[manifest.dataset_id].manifest.quality_status == "blocked"
    fields = {
        "dataset_id": manifest.dataset_id,
        "quality_acknowledgement_id": acknowledgement.acknowledgement_id,
        "artifact_sha256": manifest.normalized_sha256,
        "analysis_unit": "sample",
        "operation_id": "test_operation",
        "operation_version": "1",
        "declared_target": "outcome",
        "modality_ids": tuple(item.modality_id for item in specs()),
        "missing_modality_policy": "explicit_mask",
        "calibration_policy": "held_out",
        "validated_options": {},
        "assumption_notes": (),
    }
    plan = AnalysisPlan(
        plan_id=__import__("uuid").uuid4(), plan_hash=_digest(fields), state="draft", **fields
    )
    with pytest.raises(WorkflowError, match="quality is blocked"):
        instance.create_plan(plan)
