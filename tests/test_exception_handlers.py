from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.exception_handlers import register_exception_handlers
from src.api.middleware.request_id import REQUEST_ID_HEADER, RequestIDMiddleware
from src.domain.exceptions import BadRequestError
from src.main import app


def _create_test_app() -> FastAPI:
    test_app = FastAPI()

    test_app.add_middleware(RequestIDMiddleware)
    register_exception_handlers(test_app)

    @test_app.get("/domain-error")
    async def domain_error() -> None:
        raise BadRequestError(
            "Invalid test request",
            details={"field": "query"},
        )

    @test_app.get("/items/{item_id}")
    async def get_item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    @test_app.get("/unexpected-error")
    async def unexpected_error() -> None:
        raise RuntimeError("sensitive internal information")

    return test_app


exception_test_app = _create_test_app()


def test_domain_exception_uses_unified_error_schema() -> None:
    with TestClient(exception_test_app) as client:
        response = client.get("/domain-error")

    payload = response.json()

    assert response.status_code == 400
    assert payload["error"]["code"] == "BAD_REQUEST"
    assert payload["error"]["message"] == "Invalid test request"
    assert payload["error"]["details"] == {"field": "query"}
    assert payload["error"]["request_id"] == response.headers[REQUEST_ID_HEADER]


def test_validation_exception_uses_unified_error_schema() -> None:
    with TestClient(exception_test_app) as client:
        response = client.get("/items/not-an-integer")

    payload = response.json()

    assert response.status_code == 422
    assert payload["error"]["code"] == "VALIDATION_ERROR"
    assert payload["error"]["message"] == "Request validation failed"
    assert payload["error"]["details"]


def test_not_found_uses_unified_error_schema() -> None:
    with TestClient(app) as client:
        response = client.get("/does-not-exist")

    payload = response.json()

    assert response.status_code == 404
    assert payload["error"]["code"] == "NOT_FOUND"
    assert payload["error"]["message"] == "Not Found"
    assert payload["error"]["request_id"] == response.headers[REQUEST_ID_HEADER]


def test_unexpected_exception_does_not_leak_internal_message() -> None:
    with TestClient(
        exception_test_app,
        raise_server_exceptions=False,
    ) as client:
        response = client.get("/unexpected-error")

    payload = response.json()

    assert response.status_code == 500
    assert payload["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert payload["error"]["message"] == "Internal server error"
    assert "sensitive internal information" not in response.text
    assert payload["error"]["request_id"] == response.headers[REQUEST_ID_HEADER]