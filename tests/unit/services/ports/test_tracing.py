from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from src.services.ports.tracing import (
    TraceMetadata,
    TraceProvider,
)


class FakeTraceProvider:
    @asynccontextmanager
    async def trace(
        self,
        name: str,
        *,
        metadata: TraceMetadata | None = None,
    ) -> AsyncIterator[None]:
        yield

    @asynccontextmanager
    async def span(
        self,
        name: str,
        *,
        metadata: TraceMetadata | None = None,
    ) -> AsyncIterator[None]:
        yield


def test_fake_trace_provider_satisfies_protocol() -> None:
    provider = FakeTraceProvider()

    assert isinstance(provider, TraceProvider)


def test_object_missing_trace_method_does_not_satisfy_protocol() -> None:
    class InvalidTraceProvider:
        @asynccontextmanager
        async def span(
            self,
            name: str,
            *,
            metadata: TraceMetadata | None = None,
        ) -> AsyncIterator[None]:
            yield

    provider = InvalidTraceProvider()

    assert not isinstance(provider, TraceProvider)