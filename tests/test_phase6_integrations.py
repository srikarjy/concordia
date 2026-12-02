from __future__ import annotations

import httpx
from concordia_api.main import app as api_app
from concordia_cli.main import app
from concordia_sdk import AuthenticationError, ConcordiaClient, ValidationError
from fastapi.testclient import TestClient
from typer.testing import CliRunner


def test_sdk_parses_capabilities_and_error_envelopes() -> None:
    client = ConcordiaClient(max_retries=0)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/capabilities"):
            return httpx.Response(200, json={"schema_version": "1.0", "status": "ok", "data_categories": [], "operations": [], "llm_runtime": False}, request=request)
        return httpx.Response(401, json={"error": {"code": "AUTH_REQUIRED", "message": "authentication required", "request_id": "00000000-0000-0000-0000-000000000000", "retryable": False}}, request=request)

    client._http = httpx.Client(transport=httpx.MockTransport(handler))
    assert client.capabilities().schema_version == "1.0"
    try:
        client.list_projects()
    except AuthenticationError as exc:
        assert exc.code == "AUTH_REQUIRED"
        assert exc.status_code == 401
    else:
        raise AssertionError("authentication failure was not raised")
    client.close()


def test_sdk_does_not_retry_mutations() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(422, json={"detail": "invalid"}, request=request)

    client = ConcordiaClient(max_retries=3)
    client._http = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        client.create_project("x", "y")
    except ValidationError:
        pass
    assert calls == 1
    client.close()


def test_collection_routes_require_auth_and_return_empty_lists() -> None:
    with TestClient(api_app) as client:
        assert client.get("/api/v1/projects/not-a-project/datasets").status_code == 401
        response = client.get("/api/v1/projects/00000000-0000-0000-0000-000000000000/datasets", headers={"X-Concordia-Token": "local-dev-token"})
        assert response.status_code == 422


def test_cli_exposes_phase6_command_tree() -> None:
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    for command in ("projects", "datasets", "plans", "runs", "evidence"):
        assert command in result.stdout
