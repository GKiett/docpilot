import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.exception_handlers import register_exception_handlers
from src.api.middleware.logging import RequestLoggingMiddleware
from src.api.middleware.request_id import RequestIDMiddleware
from src.api.router import api_router
from src.api.routers.system import router as system_router
from src.config.logging import configure_logging
from src.config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


def create_app(app_settings: Settings | None = None) -> FastAPI:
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