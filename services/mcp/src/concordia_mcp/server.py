from __future__ import annotations

import os
from typing import Any, cast

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("concordia-read-only")


def _get(path: str) -> Any:
    response = httpx.get(
        f"{os.environ.get('CONCORDIA_API_URL', 'http://127.0.0.1:8000')}{path}",
        headers={"X-Concordia-Token": os.environ.get("CONCORDIA_LOCAL_TOKEN", "local-dev-token")},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


@mcp.tool()
def list_projects() -> list[dict[str, Any]]:
    """List projects permitted by the configured local/API identity."""
    return cast(list[dict[str, Any]], _get("/api/v1/projects"))


@mcp.tool()
def get_run_status(run_id: str) -> dict[str, Any]:
    """Retrieve status for one authorized run; never starts or changes a run."""
    return cast(dict[str, Any], _get(f"/api/v1/runs/{run_id}"))


@mcp.tool()
def get_run_findings(run_id: str) -> list[dict[str, Any]]:
    """Retrieve typed credibility findings for one authorized run."""
    return cast(list[dict[str, Any]], _get(f"/api/v1/runs/{run_id}/findings"))


@mcp.tool()
def get_report_summary(run_id: str) -> str:
    """Retrieve the deterministic report text; it contains its own limitations."""
    response = httpx.get(
        f"{os.environ.get('CONCORDIA_API_URL', 'http://127.0.0.1:8000')}/api/v1/runs/{run_id}/report",
        headers={"X-Concordia-Token": os.environ.get("CONCORDIA_LOCAL_TOKEN", "local-dev-token")},
        timeout=10,
    )
    response.raise_for_status()
    return response.text[:20000]


if __name__ == "__main__":
    mcp.run()
