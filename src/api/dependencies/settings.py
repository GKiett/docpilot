from typing import Annotated

from fastapi import Depends, Request

from src.config.settings import Settings


def get_app_settings(request: Request) -> Settings:
    app_settings = getattr(request.app.state, "settings", None)

    if not isinstance(app_settings, Settings):
        raise RuntimeError("Application settings are not initialized")

    return app_settings


SettingsDep = Annotated[Settings, Depends(get_app_settings)]