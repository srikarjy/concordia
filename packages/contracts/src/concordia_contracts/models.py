from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal["1.0"] = "1.0"


class DataCategory(StrEnum):
    SYNTHETIC_MULTIOMICS = "synthetic_multiomics"
    PUBLIC_DERIVED_MULTIOMICS = "public_derived_multiomics"
    DEIDENTIFIED_DERIVED_MULTIOMICS = "deidentified_derived_multiomics"


class ModalitySpec(Contract):
    modality_id: str = Field(min_length=1, max_length=80, pattern=r"^[a-z][a-z0-9_]*$")
    display_label: str = Field(min_length=1, max_length=120)
    feature_namespace: str = Field(min_length=1, max_length=200)
    source_ref: str = Field(min_length=1, max_length=200)
    unit_policy: str = Field(min_length=1, max_length=200)
    allowed_missingness: Literal["explicit_mask", "reject"]


class Project(Contract):
    project_id: UUID
    name: str = Field(min_length=1, max_length=120)
    purpose: str = Field(min_length=1, max_length=2000)
    data_category: DataCategory
    owner_id: str = Field(default="local-user", min_length=1, max_length=120)
    data_policy: str = Field(default="permitted_derived_features", min_length=1, max_length=200)
    storage_profile: Literal["local_managed"] = "local_managed"
    created_at: datetime


class DatasetManifest(Contract):
    dataset_id: UUID
    project_id: UUID
    data_category: DataCategory
    source_label: str = Field(min_length=1, max_length=200)
    license: str = Field(min_length=1, max_length=200)
    modalities: tuple[ModalitySpec, ...] = Field(min_length=1)
    original_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    normalized_artifact_id: UUID
    normalized_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    quality_status: Literal["review_required", "approved", "blocked"]
    quality_report_id: UUID


class WarningRecord(Contract):
    warning_id: str = Field(min_length=1, max_length=100)
    rule_id: str = Field(min_length=1, max_length=100)
    severity: Literal["info", "warning", "block"]
    message: str = Field(min_length=1, max_length=1000)


class QualityReport(Contract):
    quality_report_id: UUID
    dataset_id: UUID
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    eligible: bool
    row_count: int = Field(ge=0)
    modality_inventory: tuple[str, ...] = Field(min_length=1)
    missingness_summary: dict[str, float] = Field(default_factory=dict)
    warnings: tuple[WarningRecord, ...] = ()
    blocked_reasons: tuple[str, ...] = ()


class QualityAcknowledgement(Contract):
    acknowledgement_id: UUID
    dataset_id: UUID
    quality_report_id: UUID
    quality_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    warning_ids: tuple[str, ...] = ()
    acknowledged_at: datetime


class AnalysisPlan(Contract):
    plan_id: UUID
    dataset_id: UUID
    quality_acknowledgement_id: UUID
    artifact_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    analysis_unit: Literal["cohort", "sample"]
    operation_id: str = Field(min_length=1, max_length=100)
    operation_version: str = Field(min_length=1, max_length=40)
    declared_target: str | None = Field(default=None, max_length=200)
    modality_ids: tuple[str, ...] = ()
    missing_modality_policy: Literal["explicit_mask", "complete_case", "not_applicable"]
    calibration_policy: Literal["held_out", "not_applicable"]
    validated_options: dict[str, Any] = Field(default_factory=dict)
    groups: tuple[str, ...] = ()
    inclusion_criteria: str = Field(default="all_eligible_rows", max_length=500)
    resource_limits: dict[str, int] = Field(default_factory=dict)
    assumption_notes: tuple[str, ...] = ()
    plan_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    state: Literal["draft", "approved"]


class Run(Contract):
    run_id: UUID
    plan_id: UUID
    plan_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    status: Literal[
        "queued", "running", "checking", "published", "rejected", "failed", "cancelled", "blocked"
    ]
    stage: str = Field(min_length=1, max_length=80)
    attempt: int = Field(ge=1)
    resource_limits: dict[str, int] = Field(default_factory=dict)
    created_at: datetime
    result_refs: tuple[UUID, ...] = ()
    calibration_refs: tuple[UUID, ...] = ()
    missing_modality_evaluation_refs: tuple[UUID, ...] = ()
    failure_code: str | None = None
    run_manifest_id: UUID | None = None
    result_artifact_id: UUID | None = None
    diagnostic_artifact_id: UUID | None = None
    evidence_bundle_id: UUID | None = None
    evidence_artifact_id: UUID | None = None
    markdown_report_artifact_id: UUID | None = None
    html_report_artifact_id: UUID | None = None
    idempotency_key: str | None = Field(default=None, max_length=200)


class RunManifest(Contract):
    run_manifest_id: UUID
    run_id: UUID
    plan_id: UUID
    dataset_id: UUID
    input_artifact_id: UUID
    input_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    plan_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    method_id: str = Field(min_length=1, max_length=100)
    method_version: str = Field(min_length=1, max_length=40)
    source_commit: str = Field(min_length=1, max_length=100)
    lock_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    runtime_ms: float = Field(ge=0)
    peak_memory_kb: int = Field(ge=0)
    status: Literal["published", "failed", "cancelled", "blocked"]
    result_artifact_id: UUID | None = None
    diagnostic_artifact_id: UUID | None = None
    result_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    diagnostic_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    split_manifest: dict[str, Any] = Field(default_factory=dict)
    calibration_manifest: dict[str, Any] = Field(default_factory=dict)
    missing_modality_manifest: dict[str, Any] = Field(default_factory=dict)
    limitations: tuple[str, ...] = ()
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    created_at: datetime


class ResultRow(Contract):
    result_id: UUID
    run_id: UUID
    metric: str = Field(min_length=1, max_length=120)
    value: float | None = None
    unit: str | None = Field(default=None, max_length=80)
    numerator: int | None = None
    denominator: int | None = None
    lower: float | None = None
    upper: float | None = None
    uncertainty_method: str | None = Field(default=None, max_length=120)
    calibration_status: str | None = Field(default=None, max_length=120)
    modality_mask: dict[str, int] = Field(default_factory=dict)
    applicability_status: Literal["estimable", "not_estimable"]
    method_id: str = Field(min_length=1, max_length=100)
    method_version: str = Field(min_length=1, max_length=40)
    limitation: str | None = Field(default=None, max_length=1000)


class Finding(Contract):
    finding_id: UUID
    check_id: str = Field(min_length=1, max_length=120)
    check_version: str = Field(min_length=1, max_length=40)
    severity: Literal["info", "warning", "block"]
    reason: str = Field(min_length=1, max_length=1000)
    evidence_refs: tuple[str, ...] = ()
    limitation: str = Field(min_length=1, max_length=1000)
    suggested_review: str = Field(min_length=1, max_length=1000)


class EvidenceBundle(Contract):
    bundle_id: UUID
    run_id: UUID
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_refs: tuple[UUID, ...] = ()
    result_refs: tuple[UUID, ...] = ()
    findings: tuple[UUID, ...] = ()
    chart_specs: tuple[UUID, ...] = ()
    provenance: dict[str, str] = Field(default_factory=dict)
    limitations: tuple[str, ...] = ()
    bundle_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    bundle_artifact_id: UUID | None = None
    bundle_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    markdown_report_artifact_id: UUID | None = None
    markdown_report_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    html_report_artifact_id: UUID | None = None
    html_report_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    created_at: datetime | None = None


class EvidenceSearchResult(Contract):
    evidence_id: str = Field(min_length=1, max_length=200)
    run_id: UUID
    excerpt: str = Field(min_length=1, max_length=1000)
    source_type: Literal["report", "finding", "provenance"]
    source_label: str = Field(min_length=1, max_length=200)
    artifact_id: UUID


class ExplanationClaim(Contract):
    claim: str = Field(min_length=1, max_length=1000)
    evidence_ids: tuple[str, ...] = Field(min_length=1)
    validation_status: Literal["verified"]


class ExplanationResponse(Contract):
    source_bundle_id: UUID
    provider: str = Field(min_length=1, max_length=120)
    claims: tuple[ExplanationClaim, ...]
    limitations: tuple[str, ...] = ()
    source_status: Literal["verified", "fallback", "unavailable"]
    fallback_status: Literal["not_used", "deterministic_template", "validation_failed", "unavailable"]


class EvaluationResult(Contract):
    protocol_id: str = Field(min_length=1, max_length=120)
    protocol_version: str = Field(min_length=1, max_length=40)
    fixture_set: Literal["development", "held_out"]
    cases: int = Field(ge=0)
    expected_blocks: int = Field(ge=0)
    detected_blocks: int = Field(ge=0)
    precision: float = Field(ge=0, le=1)
    recall: float = Field(ge=0, le=1)
    false_positives: int = Field(ge=0)
    missed_blocking_cases: int = Field(ge=0)
    runtime_ms: float = Field(ge=0)
    peak_memory_kb: int = Field(ge=0)
    limitations: tuple[str, ...] = ()
    result_digest: str = Field(pattern=r"^[0-9a-f]{64}$")


class ErrorBody(Contract):
    code: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=1000)
    request_id: UUID
    retryable: bool


class ErrorEnvelope(Contract):
    error: ErrorBody
