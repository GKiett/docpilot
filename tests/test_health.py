from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.config.settings import Settings
from src.main import create_app


def create_system_test_app() -> FastAPI:
    settings = Settings.model_validate(
        {
            "app_env": "development",
        }
    )

    return create_app(
        settings,
        readiness_checks={},
    )


def test_health_endpoint() -> None:
    app = create_system_test_app()

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_ready_endpoint() -> None:
    app = create_system_test_app()

    with TestClient(app) as client:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_system_endpoints_are_not_under_api_v1() -> None:
    app = create_system_test_app()
    api_v1_prefix = app.state.settings.api_v1_prefix

    with TestClient(app) as client:
        health_response = client.get(f"{api_v1_prefix}/health")
        ready_response = client.get(f"{api_v1_prefix}/ready")

    assert health_response.status_code == 404
    assert ready_response.status_code == 404


def test_create_app_registers_core_readiness_checks() -> None:
    settings = Settings.model_validate(
        {
            "app_env": "development",
        }
    )

    app = create_app(settings)

    registered_checks = set(app.state.readiness_checks)

    assert registered_checks == {
        "postgres",
        "redis",
        "chromadb",
    }