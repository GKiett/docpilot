from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from src.api.dependencies.readiness import dependencies_are_ready
from src.api.dependencies.settings import SettingsDep
from src.schemas.health import HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
async def health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(
        service=settings.app_name,
        status="healthy",
        environment=settings.app_env,
    )


@router.get("/ready", response_model=HealthResponse)
async def ready(
    request: Request,
    settings: SettingsDep,
) -> HealthResponse | JSONResponse:
    application_ready = bool(
        getattr(request.app.state, "ready", False)
    )
    dependencies_ready = await dependencies_are_ready(request)

    is_ready = application_ready and dependencies_ready

    payload = HealthResponse(
        service=settings.app_name,
        status="ready" if is_ready else "not_ready",
        environment=settings.app_env,
    )

    if not is_ready:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )

    return payload