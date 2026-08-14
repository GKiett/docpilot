import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.dependencies.readiness import (
    ReadinessChecks,
    register_readiness_check,
)
from src.api.exception_handlers import register_exception_handlers
from src.api.middleware.logging import RequestLoggingMiddleware
from src.api.middleware.request_id import RequestIDMiddleware
from src.api.router import api_router
from src.api.routers.system import router as system_router
from src.config.logging import configure_logging
from src.config.settings import Settings, get_settings
from src.infrastructure.readiness import (
    check_chroma,
    check_postgres,
    check_redis,
)

logger = logging.getLogger(__name__)


def build_core_readiness_checks(
    settings: Settings,
) -> ReadinessChecks:
    postgres_dsn = (
        settings.database.dsn.get_secret_value()
        if settings.database.dsn is not None
        else None
    )

    redis_url = (
        settings.redis.url.get_secret_value()
        if settings.redis.url is not None
        else None
    )

    async def postgres_ready() -> bool:
        return await check_postgres(postgres_dsn)

    async def redis_ready() -> bool:
        return await check_redis(redis_url)

    async def chromadb_ready() -> bool:
        return await check_chroma(
            settings.chroma.host,
            settings.chroma.port,
        )

    return {
        "postgres": postgres_ready,
        "redis": redis_ready,
        "chromadb": chromadb_ready,
    }


def create_app(
    app_settings: Settings | None = None,
    readiness_checks: ReadinessChecks | None = None,
) -> FastAPI:
    resolved_settings = app_settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(resolved_settings.log_level)

        logger.info(
            "Starting %s in %s mode",
            resolved_settings.app_name,
            resolved_settings.app_env,
        )

        app.state.ready = True

        try:
            yield
        finally:
            app.state.ready = False

            logger.info(
                "Stopping %s",
                resolved_settings.app_name,
            )

    app = FastAPI(
        title="DocPilot API",
        version="0.1.0",
        description="RAG assistant for technical documentation",
        lifespan=lifespan,
    )

    app.state.settings = resolved_settings

    resolved_readiness_checks = (
        build_core_readiness_checks(resolved_settings)
        if readiness_checks is None
        else readiness_checks
    )

    for name, check in resolved_readiness_checks.items():
        register_readiness_check(
            app,
            name,
            check,
        )

    cors_allowed_origins = resolved_settings.get_cors_allowed_origins()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_allowed_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RequestIDMiddleware)

    register_exception_handlers(app)

    app.include_router(system_router)
    app.include_router(
        api_router,
        prefix=resolved_settings.api_v1_prefix,
    )

    return app


app = create_app()