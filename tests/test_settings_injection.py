from fastapi.testclient import TestClient

from src.config.settings import Settings
from src.main import create_app


def test_create_app_stores_injected_settings() -> None:
    injected_settings = Settings.model_validate(
        {
            "app_name": "docpilot-injected",
            "app_env": "development",
        }
    )

    app = create_app(injected_settings)

    assert app.state.settings is injected_settings


def test_health_uses_injected_settings() -> None:
    injected_settings = Settings.model_validate(
        {
            "app_name": "docpilot-injected",
            "app_env": "development",
        }
    )

    app = create_app(injected_settings)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "service": "docpilot-injected",
        "status": "healthy",
        "environment": "development",
    }


def test_custom_api_prefix_is_stored_in_injected_settings() -> None:
    injected_settings = Settings.model_validate(
        {
            "app_env": "development",
            "api_v1_prefix": "/custom/v1",
        }
    )

    app = create_app(injected_settings)

    assert app.state.settings.api_v1_prefix == "/custom/v1"