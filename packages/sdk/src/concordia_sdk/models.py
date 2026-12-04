from __future__ import annotations

from typing import Any
from uuid import UUID

from concordia_contracts import (
    AnalysisPlan,
    DatasetManifest,
    EvidenceBundle,
    EvidenceSearchResult,
    Finding,
    Project,
    QualityAcknowledgement,
    QualityReport,
    ResultRow,
    Run,
    RunManifest,
)
from pydantic import BaseModel, ConfigDict


class Capabilities(BaseModel):
    schema_version: str
    status: str
    data_categories: tuple[str, ...]
    operations: tuple[str, ...]
    llm_runtime: bool


class EvidenceResponse(BaseModel):
    bundle: EvidenceBundle | None = None
    evidence: dict[str, Any]


class ResultsResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    method: str
    method_version: str
    result_rows: tuple[Any, ...] = ()


class ErrorPayload(BaseModel):
    code: str = "HTTP_ERROR"
    message: str
    request_id: UUID | None = None
    retryable: bool = False


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    error: ErrorPayload


__all__ = [
    "AnalysisPlan", "Capabilities", "DatasetManifest", "EvidenceBundle",
    "EvidenceResponse", "EvidenceSearchResult", "ErrorResponse", "Finding",
    "Project", "QualityAcknowledgement", "QualityReport", "ResultRow", "ResultsResponse", "Run",
    "RunManifest",
]
