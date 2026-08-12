from fastapi.testclient import TestClient

from src.main import app


def test_health_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_ready_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_system_endpoints_are_not_under_api_v1() -> None:
    api_v1_prefix = app.state.settings.api_v1_prefix

    with TestClient(app) as client:
        health_response = client.get(f"{api_v1_prefix}/health")
        ready_response = client.get(f"{api_v1_prefix}/ready")

    assert health_response.status_code == 404
    assert ready_response.status_code == 404