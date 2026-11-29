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
        assert "modality_adaptive_gated_linear_v1" in capabilities.json()["operations"]
        assert "complete_modality_logistic_v1" in capabilities.json()["operations"]


def test_workflow_requires_local_token() -> None:
    with TestClient(app) as client:
        assert client.get("/api/v1/projects").status_code == 401
