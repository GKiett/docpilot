from fastapi.testclient import TestClient

from src.api.router import api_router
from src.config.settings import settings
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
    with TestClient(app) as client:
        health_response = client.get(f"{settings.api_v1_prefix}/health")
        ready_response = client.get(f"{settings.api_v1_prefix}/ready")

    assert health_response.status_code == 404
    assert ready_response.status_code == 404


def test_business_router_uses_api_v1_prefix() -> None:
    assert api_router.prefix == settings.api_v1_prefix