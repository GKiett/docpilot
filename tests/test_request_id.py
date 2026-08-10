from uuid import UUID

from fastapi.testclient import TestClient

from src.main import app


def test_response_has_request_id_header() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    request_id = response.headers["X-Request-ID"]
    parsed_request_id = UUID(request_id)

    assert parsed_request_id.version == 4
    assert str(parsed_request_id) == request_id


def test_each_request_has_unique_request_id() -> None:
    with TestClient(app) as client:
        first_response = client.get("/health")
        second_response = client.get("/health")

    first_request_id = first_response.headers["X-Request-ID"]
    second_request_id = second_response.headers["X-Request-ID"]

    assert first_request_id != second_request_id


def test_not_found_response_has_request_id_header() -> None:
    with TestClient(app) as client:
        response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert "X-Request-ID" in response.headers