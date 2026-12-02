from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx


class ConcordiaClient:
    """Small authenticated REST client; the API remains the policy authority."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000", token: str = "local-dev-token") -> None:
        self.base_url = base_url.rstrip("/")
        self.headers = {"X-Concordia-Token": token}

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        response = httpx.request(method, f"{self.base_url}{path}", headers=self.headers, **kwargs)
        response.raise_for_status()
        return response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text

    def capabilities(self) -> Any:
        return self._request("GET", "/api/v1/capabilities")

    def list_projects(self) -> Any:
        return self._request("GET", "/api/v1/projects")

    def create_project(self, name: str, purpose: str, data_category: str = "synthetic_multiomics") -> Any:
        return self._request("POST", "/api/v1/projects", json={"name": name, "purpose": purpose, "data_category": data_category})

    def upload_dataset(self, project_id: UUID | str, dataset_path: Path, modalities: list[dict[str, str]], source_label: str = "local", license_name: str = "user-declared") -> Any:
        suffix = dataset_path.suffix.lower()
        content_type = {
            ".csv": "text/csv",
            ".parquet": "application/octet-stream",
        }.get(suffix)
        if content_type is None:
            raise ValueError("dataset_path must have a .csv or .parquet suffix")
        with dataset_path.open("rb") as handle:
            files = {"file": (dataset_path.name, handle, content_type)}
            data = {"source_label": source_label, "license_name": license_name, "modalities": json.dumps(modalities)}
            return self._request("POST", f"/api/v1/projects/{project_id}/datasets", files=files, data=data)

    def upload_csv(self, project_id: UUID | str, csv_path: Path, modalities: list[dict[str, str]], source_label: str = "local", license_name: str = "user-declared") -> Any:
        return self.upload_dataset(project_id, csv_path, modalities, source_label, license_name)

    def quality(self, dataset_id: UUID | str) -> Any:
        return self._request("GET", f"/api/v1/datasets/{dataset_id}/quality")

    def acknowledge(self, dataset_id: UUID | str, digest: str, warning_ids: list[str]) -> Any:
        return self._request("POST", f"/api/v1/datasets/{dataset_id}/acknowledgements", json={"digest": digest, "warning_ids": warning_ids})

    def create_plan(self, payload: dict[str, Any]) -> Any:
        return self._request("POST", "/api/v1/analysis-plans", json=payload)

    def approve_plan(self, plan_id: UUID | str, plan_hash: str) -> Any:
        return self._request("POST", f"/api/v1/analysis-plans/{plan_id}/approve", params={"plan_hash": plan_hash})

    def run(self, plan_id: UUID | str) -> Any:
        return self._request("POST", "/api/v1/runs", params={"plan_id": plan_id})

    def report(self, run_id: UUID | str) -> str:
        return str(self._request("GET", f"/api/v1/runs/{run_id}/report"))
