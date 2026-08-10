import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.exception_handlers import register_exception_handlers
from src.api.middleware.logging import RequestLoggingMiddleware
from src.api.middleware.request_id import RequestIDMiddleware
from src.api.router import api_router
from src.api.routers.system import router as system_router
from src.config.logging import configure_logging
from src.config.settings import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(settings.log_level)
    logger.info("Starting %s in %s mode", settings.app_name, settings.app_env)
    app.state.ready = True
    try:
        yield
    finally:
        app.state.ready = False
        logger.info("Stopping %s", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title="DocPilot API",
        version="0.1.0",
        description="RAG assistant for technical documentation",
        lifespan=lifespan,
    )

    cors_allowed_origins = settings.get_cors_allowed_origins()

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
    app.include_router(api_router)

    return app


app = create_app()
