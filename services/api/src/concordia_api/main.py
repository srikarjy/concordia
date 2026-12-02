from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Annotated, Literal, cast
from uuid import UUID, uuid4

from concordia_contracts import AnalysisPlan, DataCategory, ErrorBody, ErrorEnvelope, ModalitySpec
from concordia_core import (
    REGISTERED_METHODS,
    ConcordiaWorkflow,
    FakeWorker,
    ScopeViolation,
    WorkflowError,
    run_frozen_evaluation,
)
from concordia_core.explanations import deterministic_explanation, fallback_explanation
from concordia_storage import SQLiteIngestionRepository, SQLiteMetadataStore
from fastapi import (
    Body,
    Depends,
    FastAPI,
    File,
    Form,
    Header,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

_data_root = Path(os.environ.get("CONCORDIA_DATA_ROOT", ".concordia"))
_metadata = SQLiteMetadataStore(_data_root / "metadata.sqlite3")
_ingestion_repository = SQLiteIngestionRepository(_data_root / "metadata.sqlite3", _data_root / "artifacts")
_worker = FakeWorker()
workflow = ConcordiaWorkflow(_ingestion_repository)
app = FastAPI(title="Concordia API", version="0.1.0")
_web_root = Path(os.environ.get("CONCORDIA_WEB_ROOT", "apps/web/dist"))
if not _web_root.exists():
    _web_root = Path("apps/web")


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    purpose: str = Field(min_length=1, max_length=2000)
    data_category: DataCategory
    data_policy: str = Field(default="permitted_derived_features", min_length=1, max_length=200)
    storage_profile: Literal["local_managed"] = "local_managed"


class PlanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: UUID
    quality_acknowledgement_id: UUID
    operation_id: str = Field(default="modality_adaptive_gated_linear_v1", pattern=r"^[a-z0-9_]+$")
    declared_target: str = "outcome"
    modality_ids: list[str]
    missing_modality_policy: str = "explicit_mask"
    calibration_policy: str = "held_out"
    seed: int = Field(default=17, ge=0, le=100000)
    groups: list[str] = []
    inclusion_criteria: str = Field(default="all_eligible_rows", max_length=500)
    deadline_seconds: int = Field(default=60, ge=1, le=60)
    memory_mb: int = Field(default=2048, ge=64, le=2048)


class PlanApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    confirmation: bool = False


class RunCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_id: UUID


class ExplanationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=1000)


class EvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fixture_set: Literal["development", "held_out"]
    protocol_id: str = "concordia-credibility-v1"


class AcknowledgementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    warning_ids: list[str]
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")


def require_local_token(x_concordia_token: Annotated[str | None, Header()] = None) -> str:
    expected = os.environ.get("CONCORDIA_LOCAL_TOKEN", "local-dev-token")
    if x_concordia_token != expected:
        raise HTTPException(status_code=401, detail="authentication required")
    return x_concordia_token


def require_operator_role(
    x_concordia_role: Annotated[str | None, Header()] = None,
) -> str:
    if x_concordia_role != "operator":
        raise HTTPException(status_code=403, detail="operator authorization required")
    return x_concordia_role


def _error(code: str, message: str, status_code: int) -> JSONResponse:
    envelope = ErrorEnvelope(
        error=ErrorBody(code=code, message=message, request_id=uuid4(), retryable=False)
    )
    return JSONResponse(status_code=status_code, content=envelope.model_dump(mode="json"))


@app.on_event("startup")
def initialize() -> None:
    _metadata.initialize()


@app.exception_handler(WorkflowError)
async def workflow_error_handler(_request: object, exc: WorkflowError) -> JSONResponse:
    return _error("WORKFLOW_ERROR", str(exc), 422)


@app.exception_handler(ScopeViolation)
async def scope_error_handler(_request: object, exc: ScopeViolation) -> JSONResponse:
    return _error("SCOPE_REJECTED", str(exc), 422)


@app.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def web_home() -> FileResponse:
    return FileResponse(_web_root / "index.html")


if _web_root.exists():
    app.mount("/app", StaticFiles(directory=_web_root), name="web")


@app.get("/health/ready")
def ready() -> dict[str, str]:
    if not _metadata.is_ready():
        raise RuntimeError("metadata store is not ready")
    return {"status": "ready", "worker": _worker.health()}


@app.get("/api/v1/capabilities", dependencies=[Depends(require_local_token)])
def capabilities() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "status": "foundation-plus-workflow",
        "data_categories": [item.value for item in DataCategory],
        "operations": sorted(REGISTERED_METHODS),
        "llm_runtime": False,
    }


@app.post(
    "/api/v1/projects",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_local_token)],
)
def create_project(request: ProjectCreate) -> object:
    return workflow.create_project(
        request.name,
        request.purpose,
        request.data_category,
        data_policy=request.data_policy,
        storage_profile=request.storage_profile,
    )


@app.get("/api/v1/projects", dependencies=[Depends(require_local_token)])
def list_projects() -> list[object]:
    return list(workflow.projects.values())


@app.post(
    "/api/v1/projects/{project_id}/datasets",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_local_token)],
)
async def upload_dataset(
    project_id: UUID,
    file: Annotated[UploadFile, File()],
    source_label: Annotated[str, Form()],
    license_name: Annotated[str, Form()],
    modalities: Annotated[str, Form()],
) -> object:
    try:
        specs = [ModalitySpec.model_validate(item) for item in json.loads(modalities)]
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="modalities must be a valid modality JSON array") from exc
    manifest, _quality = workflow.register_dataset(
        project_id,
        file.filename or "upload.csv",
        await file.read(ConcordiaWorkflow.max_upload_bytes + 1),
        source_label,
        license_name,
        specs,
        content_type=file.content_type,
    )
    return manifest


@app.get("/api/v1/projects/{project_id}/datasets", dependencies=[Depends(require_local_token)])
def list_datasets(project_id: UUID) -> list[object]:
    if project_id not in workflow.projects:
        raise WorkflowError("project not found")
    return cast(list[object], [state.manifest for state in workflow.datasets.values() if state.manifest.project_id == project_id])


@app.get("/api/v1/projects/{project_id}/runs", dependencies=[Depends(require_local_token)])
def list_runs(project_id: UUID) -> list[object]:
    if project_id not in workflow.projects:
        raise WorkflowError("project not found")
    dataset_ids = {state.manifest.dataset_id for state in workflow.datasets.values() if state.manifest.project_id == project_id}
    plan_ids = {plan.plan_id for plan in workflow.plans.values() if plan.dataset_id in dataset_ids}
    return cast(list[object], [state.run for state in workflow.runs.values() if state.run.plan_id in plan_ids])


@app.get("/api/v1/datasets/{dataset_id}", dependencies=[Depends(require_local_token)])
def get_dataset(dataset_id: UUID) -> object:
    return workflow._dataset(dataset_id).manifest


@app.get("/api/v1/datasets/{dataset_id}/quality", dependencies=[Depends(require_local_token)])
def get_quality(dataset_id: UUID) -> object:
    return workflow._dataset(dataset_id).quality


@app.post(
    "/api/v1/datasets/{dataset_id}/acknowledgements",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_local_token)],
)
def acknowledge(dataset_id: UUID, request: AcknowledgementRequest) -> object:
    return workflow.acknowledge(dataset_id, request.warning_ids, request.digest)


@app.post(
    "/api/v1/analysis-plans",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_local_token)],
)
def create_plan(request: PlanCreate) -> object:
    dataset = workflow._dataset(request.dataset_id)
    if dataset.quality.warnings and dataset.acknowledgement is None:
        raise WorkflowError("acknowledge dataset warnings before planning")
    if set(request.modality_ids) != {item.modality_id for item in dataset.manifest.modalities}:
        raise WorkflowError("plan modality set must match the registered dataset")
    fields = {
        "dataset_id": request.dataset_id,
        "quality_acknowledgement_id": request.quality_acknowledgement_id,
        "artifact_sha256": dataset.manifest.normalized_sha256,
        "analysis_unit": "sample",
        "operation_id": request.operation_id,
        "operation_version": "1",
        "declared_target": request.declared_target,
        "modality_ids": tuple(request.modality_ids),
        "missing_modality_policy": request.missing_modality_policy,
        "calibration_policy": request.calibration_policy,
        "validated_options": {"seed": request.seed},
        "groups": tuple(request.groups),
        "inclusion_criteria": request.inclusion_criteria,
        "resource_limits": {"deadline_seconds": request.deadline_seconds, "memory_mb": request.memory_mb},
        "assumption_notes": (
            "Synthetic or permitted derived features; associational evaluation only.",
        ),
    }
    from concordia_core.workflow import _digest

    plan = AnalysisPlan.model_validate(
        {
            "plan_id": uuid4(),
            "plan_hash": _digest({"schema_version": "1.0", **fields}),
            "state": "draft",
            **fields,
        }
    )
    return workflow.create_plan(plan)


@app.post("/api/v1/analysis-plans/{plan_id}/approve", dependencies=[Depends(require_local_token)])
def approve_plan(
    plan_id: UUID,
    request: Annotated[PlanApproval | None, Body()] = None,
    plan_hash: Annotated[str | None, Query()] = None,
) -> object:
    digest = (request.digest if request else None) or plan_hash
    if not digest or (request is not None and not request.confirmation):
        raise HTTPException(status_code=422, detail="plan approval requires digest and confirmation")
    return workflow.approve_plan(plan_id, digest)


@app.get("/api/v1/analysis-plans/{plan_id}", dependencies=[Depends(require_local_token)])
def get_plan(plan_id: UUID) -> object:
    return cast(object, workflow._plan(plan_id))


@app.post(
    "/api/v1/runs",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_local_token)],
)
def start_run(
    request: Annotated[RunCreate | None, Body()] = None,
    plan_id: Annotated[UUID | None, Query()] = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> object:
    selected_plan = request.plan_id if request else plan_id
    if selected_plan is None:
        raise HTTPException(status_code=422, detail="plan_id is required")
    return workflow.execute(selected_plan, idempotency_key=idempotency_key).run


@app.get("/api/v1/runs/{run_id}", dependencies=[Depends(require_local_token)])
def get_run(run_id: UUID) -> object:
    return workflow.get_run(run_id).run


@app.get("/api/v1/runs/{run_id}/results", dependencies=[Depends(require_local_token)])
def get_results(run_id: UUID) -> object:
    return workflow.get_run(run_id).results


@app.get("/api/v1/runs/{run_id}/findings", dependencies=[Depends(require_local_token)])
def get_findings(run_id: UUID) -> object:
    return workflow.get_run(run_id).findings


@app.post(
    "/api/v1/evaluations",
    dependencies=[Depends(require_local_token), Depends(require_operator_role)],
)
def run_evaluation(request: EvaluationRequest) -> object:
    if request.protocol_id != "concordia-credibility-v1":
        raise HTTPException(status_code=422, detail="evaluation protocol is unavailable")
    return run_frozen_evaluation(request.fixture_set)


@app.get("/api/v1/runs/{run_id}/manifest", dependencies=[Depends(require_local_token)])
def get_manifest(run_id: UUID) -> object:
    state = workflow.get_run(run_id)
    return {"run": state.run, "manifest": state.manifest}


@app.post("/api/v1/runs/{run_id}/cancel", status_code=status.HTTP_202_ACCEPTED, dependencies=[Depends(require_local_token)])
def cancel_run(run_id: UUID) -> object:
    return workflow.cancel_run(run_id)


@app.get("/api/v1/runs/{run_id}/evidence", dependencies=[Depends(require_local_token)])
def get_evidence(run_id: UUID) -> object:
    state = workflow.get_run(run_id)
    evidence = workflow.get_verified_evidence(run_id)
    return {"bundle": state.evidence, "evidence": evidence}


@app.get("/api/v1/evidence/search", dependencies=[Depends(require_local_token)])
def search_evidence(
    q: Annotated[str, Query(min_length=1, max_length=200)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[dict[str, object]]:
    return workflow.search_evidence(q, limit)


@app.get("/api/v1/runs/{run_id}/report", dependencies=[Depends(require_local_token)])
def get_report(
    run_id: UUID,
    report_format: Annotated[Literal["markdown", "html"], Query(alias="format")] = "markdown",
) -> Response:
    content = workflow.get_report(run_id, report_format)
    media_type = "text/html" if report_format == "html" else "text/markdown"
    return Response(content=content, media_type=media_type)


@app.get("/api/v1/artifacts/{artifact_id}", dependencies=[Depends(require_local_token)])
def get_artifact(artifact_id: UUID) -> Response:
    content, media_type = workflow.get_verified_artifact(artifact_id)
    return Response(content=content, media_type=media_type)


@app.post("/api/v1/runs/{run_id}/explanations", dependencies=[Depends(require_local_token)])
def explain(run_id: UUID, request: ExplanationRequest) -> dict[str, object]:
    evidence = workflow.get_verified_evidence(run_id)
    try:
        response = deterministic_explanation(evidence, request.question)
    except Exception as exc:
        response = fallback_explanation(evidence, f"Optional explanation validation failed: {type(exc).__name__}.")
    return response.model_dump(mode="json")
