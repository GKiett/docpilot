from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.dependencies.readiness import register_readiness_check
from src.api.routers.system import router as system_router
from src.config.settings import Settings


@asynccontextmanager
async def readiness_lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.ready = True

    try:
        yield
    finally:
        app.state.ready = False


def create_readiness_test_app() -> FastAPI:
    test_app = FastAPI(lifespan=readiness_lifespan)

    test_app.state.settings = Settings.model_validate(
        {
            "app_env": "development",
        }
    )

    test_app.include_router(system_router)

    return test_app


def test_ready_returns_503_when_dependency_is_not_ready() -> None:
    async def failing_dependency() -> bool:
        return False

    test_app = create_readiness_test_app()

    register_readiness_check(
        test_app,
        "test_dependency",
        failing_dependency,
    )

    with TestClient(test_app) as client:
        health_response = client.get("/health")
        ready_response = client.get("/ready")

    assert health_response.status_code == 200
    assert ready_response.status_code == 503
    assert ready_response.json()["status"] == "not_ready"


def test_ready_returns_503_when_dependency_check_raises() -> None:
    async def unavailable_dependency() -> bool:
        raise RuntimeError("dependency unavailable")

    test_app = create_readiness_test_app()

    register_readiness_check(
        test_app,
        "test_dependency",
        unavailable_dependency,
    )

    with TestClient(test_app) as client:
        response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"