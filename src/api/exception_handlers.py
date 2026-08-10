import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.api.middleware.request_id import REQUEST_ID_HEADER
from src.domain.exceptions import DocPilotError
from src.schemas.errors import ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


def _get_request_id(request: Request) -> str:
    request_id = getattr(request.state, "request_id", None)

    if isinstance(request_id, str) and request_id:
        return request_id

    return "unknown"


def _build_error_response(
    *,
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: Any | None = None,
) -> JSONResponse:
    request_id = _get_request_id(request)

    payload = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            request_id=request_id,
            details=details,
        )
    )

    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(payload),
        headers={
            REQUEST_ID_HEADER: request_id,
        },
    )


async def docpilot_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, DocPilotError):
        raise TypeError("Expected DocPilotError")

    return _build_error_response(
        request=request,
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def validation_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise TypeError("Expected RequestValidationError")

    return _build_error_response(
        request=request,
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=jsonable_encoder(exc.errors()),
    )


async def http_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):
        raise TypeError("Expected StarletteHTTPException")

    error_codes = {
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
    }

    code = error_codes.get(
        exc.status_code,
        f"HTTP_{exc.status_code}",
    )

    message = (
        exc.detail
        if isinstance(exc.detail, str)
        else "HTTP request failed"
    )

    return _build_error_response(
        request=request,
        status_code=exc.status_code,
        code=code,
        message=message,
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    request_id = _get_request_id(request)

    logger.error(
        "unexpected_exception "
        "method=%s "
        "path=%s",
        request.method,
        request.url.path,
        extra={
            "request_id": request_id,
        },
        exc_info=(
            type(exc),
            exc,
            exc.__traceback__,
        ),
    )

    return _build_error_response(
        request=request,
        status_code=500,
        code="INTERNAL_SERVER_ERROR",
        message="Internal server error",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        DocPilotError,
        docpilot_exception_handler,
    )
    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )
    app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )
    app.add_exception_handler(
        Exception,
        unexpected_exception_handler,
    )