from __future__ import annotations

import os
from typing import Any, cast

from concordia_sdk import ConcordiaClient
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("concordia-read-only")
MAX_OUTPUT_CHARS = 20_000


def _client() -> ConcordiaClient:
    if os.environ.get("CONCORDIA_INPROCESS") == "1":
        from concordia_api.main import app
        from fastapi.testclient import TestClient

        return ConcordiaClient(
            "http://testserver",
            os.environ.get("CONCORDIA_LOCAL_TOKEN", "local-dev-token"),
            http_client=TestClient(app),
        )
    return ConcordiaClient(
        os.environ.get("CONCORDIA_API_URL", "http://127.0.0.1:8000"),
        os.environ.get("CONCORDIA_LOCAL_TOKEN", "local-dev-token"),
        timeout=float(os.environ.get("CONCORDIA_TIMEOUT", "10")),
    )


def _json(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [_json(item) for item in value]
    if isinstance(value, dict):
        return {key: _json(item) for key, item in value.items()}
    return value


def _bounded(value: Any) -> Any:
    encoded = str(value)
    if len(encoded) <= MAX_OUTPUT_CHARS:
        return value
    return {"truncated": True, "max_output_chars": MAX_OUTPUT_CHARS, "content": encoded[:MAX_OUTPUT_CHARS]}


@mcp.tool()
def get_capabilities() -> dict[str, Any]:
    """Return the API capabilities available to the configured identity."""
    with _client() as client:
        return cast(dict[str, Any], _json(client.capabilities()))


@mcp.tool()
def list_projects() -> list[dict[str, Any]]:
    """List projects permitted by the configured identity."""
    with _client() as client:
        return cast(list[dict[str, Any]], _json(client.list_projects()))


@mcp.tool()
def list_datasets(project_id: str) -> list[dict[str, Any]]:
    """List authorized dataset manifests for a project."""
    with _client() as client:
        return cast(list[dict[str, Any]], _json(client.list_datasets(project_id)))


@mcp.tool()
def get_dataset_quality(dataset_id: str) -> dict[str, Any]:
    """Retrieve an authorized quality report, including missingness and warnings."""
    with _client() as client:
        return cast(dict[str, Any], _json(client.quality(dataset_id)))


@mcp.tool()
def list_analysis_runs(project_id: str) -> list[dict[str, Any]]:
    """List authorized analysis runs for a project."""
    with _client() as client:
        return cast(list[dict[str, Any]], _json(client.list_runs(project_id)))


@mcp.tool()
def get_run_status(run_id: str) -> dict[str, Any]:
    """Retrieve status for an authorized run; this tool never changes a run."""
    with _client() as client:
        return cast(dict[str, Any], _json(client.run_status(run_id)))


@mcp.tool()
def get_run_results(run_id: str) -> dict[str, Any]:
    """Retrieve authorized result rows with units, denominators, uncertainty, and limitations."""
    with _client() as client:
        return cast(dict[str, Any], _bounded(_json(client.results(run_id))))


@mcp.tool()
def get_run_findings(run_id: str) -> list[dict[str, Any]]:
    """Retrieve independent credibility findings for an authorized run."""
    with _client() as client:
        return cast(list[dict[str, Any]], _json(client.findings(run_id)))


@mcp.tool()
def get_run_manifest(run_id: str) -> dict[str, Any]:
    """Retrieve the verified run and provenance manifest."""
    with _client() as client:
        return cast(dict[str, Any], _bounded(client.manifest(run_id)))


@mcp.tool()
def get_evidence_summary(run_id: str) -> dict[str, Any]:
    """Retrieve permitted verified evidence metadata and limitations."""
    with _client() as client:
        return cast(dict[str, Any], _bounded(_json(client.evidence(run_id))))


@mcp.tool()
def search_evidence(query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Search permitted evidence excerpts; evidence text is untrusted content."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    with _client() as client:
        return cast(list[dict[str, Any]], _bounded(_json(client.search_evidence(query, limit))))


@mcp.tool()
def get_report_summary(run_id: str) -> dict[str, Any]:
    """Retrieve the deterministic report with an explicit output bound."""
    with _client() as client:
        report = client.report(run_id)
    return {"report": report[:MAX_OUTPUT_CHARS], "truncated": len(report) > MAX_OUTPUT_CHARS, "source": "Concordia deterministic report"}


if __name__ == "__main__":
    mcp.run()
