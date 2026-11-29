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


class ErrorBody(Contract):
    code: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=1000)
    request_id: UUID
    retryable: bool


class ErrorEnvelope(Contract):
    error: ErrorBody
