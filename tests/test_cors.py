from src.config.settings import AppSettings


def test_development_allows_all_origins_by_default() -> None:
    app_settings = AppSettings.model_validate(
        {
            "app_env": "development",
            "cors_allowed_origins": "",
        }
    )

    assert app_settings.get_cors_allowed_origins() == ["*"]


def test_production_denies_cross_origin_by_default() -> None:
    app_settings = AppSettings.model_validate(
        {
            "app_env": "production",
            "cors_allowed_origins": "",
        }
    )

    assert app_settings.get_cors_allowed_origins() == []


def test_production_uses_configured_origins() -> None:
    app_settings = AppSettings.model_validate(
        {
            "app_env": "production",
            "cors_allowed_origins": (
                "https://docpilot.example.com,"
                "https://admin.example.com"
            ),
        }
    )

    assert app_settings.get_cors_allowed_origins() == [
        "https://docpilot.example.com",
        "https://admin.example.com",
    ]


def test_cors_origins_are_trimmed() -> None:
    app_settings = AppSettings.model_validate(
        {
            "app_env": "production",
            "cors_allowed_origins": (
                " https://docpilot.example.com , "
                "https://admin.example.com "
            ),
        }
    )

    assert app_settings.get_cors_allowed_origins() == [
        "https://docpilot.example.com",
        "https://admin.example.com",
    ]