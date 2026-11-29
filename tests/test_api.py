from concordia_api.main import app
from fastapi.testclient import TestClient


def test_health_and_capabilities() -> None:
    with TestClient(app) as client:
        assert client.get("/health/live").json() == {"status": "ok"}
        assert client.get("/health/ready").status_code == 200
        capabilities = client.get(
            "/api/v1/capabilities", headers={"X-Concordia-Token": "local-dev-token"}
        )
        assert capabilities.status_code == 200
        assert capabilities.json()["llm_runtime"] is False


def test_workflow_requires_local_token() -> None:
    with TestClient(app) as client:
        assert client.get("/api/v1/projects").status_code == 401
