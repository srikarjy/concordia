from __future__ import annotations

import json
from pathlib import Path
from time import sleep
from typing import Any, TypeVar, cast
from uuid import UUID

import httpx
from concordia_contracts import (
    AnalysisPlan,
    DatasetManifest,
    EvidenceSearchResult,
    Finding,
    Project,
    QualityAcknowledgement,
    QualityReport,
    Run,
    RunManifest,
)
from pydantic import TypeAdapter

from .models import Capabilities, EvidenceResponse, ResultsResponse

T = TypeVar("T")


class ConcordiaError(RuntimeError):
    """Base error for failed Concordia API calls."""

    def __init__(self, message: str, *, status_code: int | None = None, code: str = "HTTP_ERROR", request_id: str | None = None, retryable: bool = False) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.request_id = request_id
        self.retryable = retryable


class AuthenticationError(ConcordiaError):
    pass


class AuthorizationError(ConcordiaError):
    pass


class NotFoundError(ConcordiaError):
    pass


class ConflictError(ConcordiaError):
    pass


class ValidationError(ConcordiaError):
    pass


class TransportError(ConcordiaError):
    pass


class ConcordiaClient:
    """Typed client for the canonical Concordia API.

    Scientific computation, authorization, state transitions, and evidence
    verification remain server-side.
    """

    def __init__(self, base_url: str = "http://127.0.0.1:8000", token: str = "local-dev-token", *, timeout: float = 10.0, max_retries: int = 2, http_client: httpx.Client | None = None) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        if not 0 <= max_retries <= 3:
            raise ValueError("max_retries must be between 0 and 3")
        self.base_url = base_url.rstrip("/")
        self._http = http_client or httpx.Client(timeout=timeout, headers={"Accept": "application/json", "X-Concordia-Token": token})
        self._http.headers.update({"Accept": "application/json", "X-Concordia-Token": token})
        self._max_retries = max_retries

    def __enter__(self) -> ConcordiaClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def _url(self, path: str) -> str:
        return f"{self.base_url}/api/v1{path}"

    def _raise_for_error(self, response: httpx.Response) -> None:
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        detail = payload.get("detail") if isinstance(payload, dict) else None
        message = str(error.get("message") or detail or response.text or "API request failed")
        code = str(error.get("code") or "HTTP_ERROR")
        request_id = str(error.get("request_id")) if error.get("request_id") else None
        retryable = bool(error.get("retryable", False))
        error_type: type[ConcordiaError] = ConcordiaError
        if response.status_code == 401:
            error_type = AuthenticationError
        elif response.status_code == 403:
            error_type = AuthorizationError
        elif response.status_code == 404:
            error_type = NotFoundError
        elif response.status_code == 409:
            error_type = ConflictError
        elif response.status_code in (400, 413, 422):
            error_type = ValidationError
        raise error_type(message, status_code=response.status_code, code=code, request_id=request_id, retryable=retryable)

    def _request(self, method: str, path: str, *, response_type: type[T] | None = None, **kwargs: Any) -> T:
        attempts = self._max_retries + 1 if method.upper() in {"GET", "HEAD"} else 1
        for attempt in range(attempts):
            try:
                response = self._http.request(method, self._url(path), **kwargs)
            except httpx.TimeoutException as exc:
                if attempt + 1 == attempts:
                    raise TransportError("request timed out", code="REQUEST_TIMEOUT", retryable=True) from exc
                sleep(0.05 * (attempt + 1))
                continue
            except httpx.HTTPError as exc:
                if attempt + 1 == attempts:
                    raise TransportError("request failed", code="TRANSPORT_ERROR", retryable=True) from exc
                sleep(0.05 * (attempt + 1))
                continue
            if response.status_code in {502, 503, 504} and attempt + 1 < attempts:
                sleep(0.05 * (attempt + 1))
                continue
            if not response.is_success:
                self._raise_for_error(response)
            if response_type is None:
                return response  # type: ignore[return-value]
            if response_type is str:
                return response.text  # type: ignore[return-value]
            validator = response_type.model_validate  # type: ignore[attr-defined]
            return cast(T, validator(response.json()))
        raise TransportError("request failed", code="TRANSPORT_ERROR", retryable=True)

    def capabilities(self) -> Capabilities:
        return self._request("GET", "/capabilities", response_type=Capabilities)

    def list_projects(self) -> list[Project]:
        response: httpx.Response = self._request("GET", "/projects")
        return TypeAdapter(list[Project]).validate_python(response.json())

    def create_project(self, name: str, purpose: str, data_category: str = "synthetic_multiomics", *, data_policy: str = "permitted_derived_features") -> Project:
        return self._request("POST", "/projects", response_type=Project, json={"name": name, "purpose": purpose, "data_category": data_category, "data_policy": data_policy, "storage_profile": "local_managed"})

    def list_datasets(self, project_id: UUID | str) -> list[DatasetManifest]:
        response: httpx.Response = self._request("GET", f"/projects/{project_id}/datasets")
        return TypeAdapter(list[DatasetManifest]).validate_python(response.json())

    def upload_dataset(self, project_id: UUID | str, dataset_path: Path, modalities: list[dict[str, str]], *, source_label: str = "local", license_name: str = "user-declared") -> DatasetManifest:
        content_type = {".csv": "text/csv", ".parquet": "application/octet-stream"}.get(dataset_path.suffix.lower())
        if content_type is None:
            raise ValueError("dataset_path must have a .csv or .parquet suffix")
        with dataset_path.open("rb") as handle:
            return self._request("POST", f"/projects/{project_id}/datasets", response_type=DatasetManifest, files={"file": (dataset_path.name, handle, content_type)}, data={"source_label": source_label, "license_name": license_name, "modalities": json.dumps(modalities)})

    def quality(self, dataset_id: UUID | str) -> QualityReport:
        return self._request("GET", f"/datasets/{dataset_id}/quality", response_type=QualityReport)

    def acknowledge(self, dataset_id: UUID | str, digest: str, warning_ids: list[str]) -> QualityAcknowledgement:
        return self._request("POST", f"/datasets/{dataset_id}/acknowledgements", response_type=QualityAcknowledgement, json={"digest": digest, "warning_ids": warning_ids})

    def create_plan(self, *, dataset_id: UUID | str, quality_acknowledgement_id: UUID | str, modality_ids: list[str], operation_id: str = "modality_adaptive_gated_linear_v1", declared_target: str = "outcome", missing_modality_policy: str = "explicit_mask", calibration_policy: str = "held_out", seed: int = 17, groups: list[str] | None = None, inclusion_criteria: str = "all_eligible_rows", deadline_seconds: int = 60, memory_mb: int = 2048) -> AnalysisPlan:
        payload = {"dataset_id": str(dataset_id), "quality_acknowledgement_id": str(quality_acknowledgement_id), "operation_id": operation_id, "declared_target": declared_target, "modality_ids": modality_ids, "missing_modality_policy": missing_modality_policy, "calibration_policy": calibration_policy, "seed": seed, "groups": groups or [], "inclusion_criteria": inclusion_criteria, "deadline_seconds": deadline_seconds, "memory_mb": memory_mb}
        return self._request("POST", "/analysis-plans", response_type=AnalysisPlan, json=payload)

    def get_plan(self, plan_id: UUID | str) -> AnalysisPlan:
        return self._request("GET", f"/analysis-plans/{plan_id}", response_type=AnalysisPlan)

    def approve_plan(self, plan_id: UUID | str, plan_hash: str) -> AnalysisPlan:
        return self._request("POST", f"/analysis-plans/{plan_id}/approve", response_type=AnalysisPlan, json={"digest": plan_hash, "confirmation": True})

    def start_run(self, plan_id: UUID | str, *, idempotency_key: str | None = None) -> Run:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return self._request("POST", "/runs", response_type=Run, headers=headers, json={"plan_id": str(plan_id)})

    def list_runs(self, project_id: UUID | str) -> list[Run]:
        response: httpx.Response = self._request("GET", f"/projects/{project_id}/runs")
        return TypeAdapter(list[Run]).validate_python(response.json())

    def run_status(self, run_id: UUID | str) -> Run:
        return self._request("GET", f"/runs/{run_id}", response_type=Run)

    def cancel_run(self, run_id: UUID | str) -> Run:
        return self._request("POST", f"/runs/{run_id}/cancel", response_type=Run)

    def results(self, run_id: UUID | str) -> ResultsResponse:
        return self._request("GET", f"/runs/{run_id}/results", response_type=ResultsResponse)

    def findings(self, run_id: UUID | str) -> list[Finding]:
        response: httpx.Response = self._request("GET", f"/runs/{run_id}/findings")
        return TypeAdapter(list[Finding]).validate_python(response.json())

    def manifest(self, run_id: UUID | str) -> dict[str, Any]:
        response: httpx.Response = self._request("GET", f"/runs/{run_id}/manifest")
        return cast(dict[str, Any], response.json())

    def run_manifest(self, run_id: UUID | str) -> RunManifest:
        return RunManifest.model_validate(self.manifest(run_id)["manifest"])

    def evidence(self, run_id: UUID | str) -> EvidenceResponse:
        return self._request("GET", f"/runs/{run_id}/evidence", response_type=EvidenceResponse)

    def search_evidence(self, query: str, limit: int = 20) -> list[EvidenceSearchResult]:
        response: httpx.Response = self._request("GET", "/evidence/search", params={"q": query, "limit": limit})
        return TypeAdapter(list[EvidenceSearchResult]).validate_python(response.json())

    def report(self, run_id: UUID | str, report_format: str = "markdown") -> str:
        if report_format not in {"markdown", "html"}:
            raise ValueError("report_format must be markdown or html")
        return self._request("GET", f"/runs/{run_id}/report", response_type=str, params={"format": report_format})

    def download_artifact(self, artifact_id: UUID | str, destination: Path) -> Path:
        response: httpx.Response = self._request("GET", f"/artifacts/{artifact_id}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(response.content)
        return destination

    def export_evidence_bundle(self, run_id: UUID | str, destination: Path) -> Path:
        evidence = self.evidence(run_id)
        if evidence.bundle is None or evidence.bundle.bundle_artifact_id is None:
            raise ConcordiaError("the run has no exportable evidence bundle", code="EVIDENCE_UNAVAILABLE", status_code=422)
        return self.download_artifact(evidence.bundle.bundle_artifact_id, destination)


__all__ = ["AuthenticationError", "AuthorizationError", "ConcordiaClient", "ConcordiaError", "ConflictError", "NotFoundError", "TransportError", "ValidationError"]
