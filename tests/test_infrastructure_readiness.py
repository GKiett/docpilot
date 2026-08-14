from typing import Any

import httpx
from pytest import MonkeyPatch

from src.infrastructure import readiness


class FakeResult:
    def scalar_one(self) -> int:
        return 1


class FakeConnection:
    async def __aenter__(self) -> "FakeConnection":
        return self

    async def __aexit__(self, *_args: object) -> None:
        return None

    async def execute(self, _statement: object) -> FakeResult:
        return FakeResult()


class FakeEngine:
    def connect(self) -> FakeConnection:
        return FakeConnection()

    async def dispose(self) -> None:
        return None


class FakeRedis:
    async def ping(self) -> bool:
        return True

    async def aclose(self) -> None:
        return None


class FailingRedis:
    async def ping(self) -> bool:
        raise ConnectionError("Redis unavailable")

    async def aclose(self) -> None:
        return None


class FakeResponse:
    is_success = True


class FakeAsyncClient:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    async def __aenter__(self) -> "FakeAsyncClient":
        return self

    async def __aexit__(self, *_args: object) -> None:
        return None

    async def get(self, _url: str) -> FakeResponse:
        return FakeResponse()


class FailingAsyncClient(FakeAsyncClient):
    async def get(self, _url: str) -> FakeResponse:
        raise httpx.ConnectError("ChromaDB unavailable")


async def test_postgres_returns_true_when_query_succeeds(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        readiness,
        "create_async_engine",
        lambda _dsn: FakeEngine(),
    )

    result = await readiness.check_postgres(
        "postgresql+asyncpg://user:password@localhost/docpilot"
    )

    assert result is True


async def test_postgres_returns_false_when_connection_fails(
    monkeypatch: MonkeyPatch,
) -> None:
    def failing_engine(_dsn: str) -> FakeEngine:
        raise ConnectionError("PostgreSQL unavailable")

    monkeypatch.setattr(
        readiness,
        "create_async_engine",
        failing_engine,
    )

    result = await readiness.check_postgres(
        "postgresql+asyncpg://user:password@localhost/docpilot"
    )

    assert result is False


async def test_redis_returns_true_when_ping_succeeds(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        readiness.Redis,
        "from_url",
        staticmethod(lambda *_args, **_kwargs: FakeRedis()),
    )

    result = await readiness.check_redis(
        "redis://localhost:6379/0"
    )

    assert result is True


async def test_redis_returns_false_when_ping_fails(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        readiness.Redis,
        "from_url",
        staticmethod(lambda *_args, **_kwargs: FailingRedis()),
    )

    result = await readiness.check_redis(
        "redis://localhost:6379/0"
    )

    assert result is False


async def test_chroma_returns_true_when_heartbeat_succeeds(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        readiness.httpx,
        "AsyncClient",
        FakeAsyncClient,
    )

    result = await readiness.check_chroma(
        "localhost",
        8001,
    )

    assert result is True


async def test_chroma_returns_false_when_request_fails(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        readiness.httpx,
        "AsyncClient",
        FailingAsyncClient,
    )

    result = await readiness.check_chroma(
        "localhost",
        8001,
    )

    assert result is False