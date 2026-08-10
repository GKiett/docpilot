from http import HTTPStatus
from typing import Any


class DocPilotError(Exception):
    code = "DOCPILOT_ERROR"
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR.value
    default_message = "DocPilot request failed"

    def __init__(
        self,
        message: str | None = None,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.details = details

        super().__init__(self.message)


class BadRequestError(DocPilotError):
    code = "BAD_REQUEST"
    status_code = HTTPStatus.BAD_REQUEST.value
    default_message = "Bad request"


class NotFoundError(DocPilotError):
    code = "NOT_FOUND"
    status_code = HTTPStatus.NOT_FOUND.value
    default_message = "Resource not found"


class ServiceUnavailableError(DocPilotError):
    code = "SERVICE_UNAVAILABLE"
    status_code = HTTPStatus.SERVICE_UNAVAILABLE.value
    default_message = "Service is unavailable"