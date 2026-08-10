import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.exception_handlers import register_exception_handlers
from src.api.middleware.logging import RequestLoggingMiddleware
from src.api.middleware.request_id import (
    REQUEST_ID_HEADER,
    RequestIDMiddleware,
)
from src.config.logging import RequestContextFilter


def create_logging_test_app() -> FastAPI:
    test_app = FastAPI()

    test_app.add_middleware(RequestLoggingMiddleware)
    test_app.add_middleware(RequestIDMiddleware)

    register_exception_handlers(test_app)

    @test_app.get("/ok")
    async def ok() -> dict[str, str]:
        return {"status": "ok"}

    @test_app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("internal test error")

    return test_app


def test_request_log_contains_structured_fields(
    caplog: pytest.LogCaptureFixture,
) -> None:
    test_app = create_logging_test_app()
    request_context_filter = RequestContextFilter()

    caplog.handler.addFilter(request_context_filter)
    caplog.set_level(
        logging.INFO,
        logger="src.api.middleware.logging",
    )

    try:
        with TestClient(test_app) as client:
            response = client.get("/ok")
    finally:
        caplog.handler.removeFilter(request_context_filter)

    request_id = response.headers[REQUEST_ID_HEADER]

    request_log = next(
        record
        for record in caplog.records
        if record.name == "src.api.middleware.logging"
        and "request_completed" in record.getMessage()
    )

    assert record_request_id(request_log) == request_id
    assert "method=GET" in request_log.getMessage()
    assert "path=/ok" in request_log.getMessage()
    assert "status_code=200" in request_log.getMessage()
    assert "duration_ms=" in request_log.getMessage()


def test_unexpected_exception_is_logged_server_side(
    caplog: pytest.LogCaptureFixture,
) -> None:
    test_app = create_logging_test_app()
    request_context_filter = RequestContextFilter()

    caplog.handler.addFilter(request_context_filter)
    caplog.set_level(
        logging.ERROR,
        logger="src.api.exception_handlers",
    )

    try:
        with TestClient(
            test_app,
            raise_server_exceptions=False,
        ) as client:
            response = client.get("/boom")
    finally:
        caplog.handler.removeFilter(request_context_filter)

    request_id = response.headers[REQUEST_ID_HEADER]

    error_log = next(
        record
        for record in caplog.records
        if record.name == "src.api.exception_handlers"
        and "unexpected_exception" in record.getMessage()
    )

    assert response.status_code == 500
    assert record_request_id(error_log) == request_id
    assert "method=GET" in error_log.getMessage()
    assert "path=/boom" in error_log.getMessage()
    assert error_log.exc_info is not None


def record_request_id(record: logging.LogRecord) -> str:
    value = record.__dict__.get("request_id")

    assert isinstance(value, str)

    return value