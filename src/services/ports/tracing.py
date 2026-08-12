from collections.abc import Mapping, Sequence
from contextlib import AbstractAsyncContextManager
from typing import Protocol, runtime_checkable

type TraceScalar = str | int | float | bool | None
type TraceMetadataValue = TraceScalar | Sequence[TraceScalar]
type TraceMetadata = Mapping[str, TraceMetadataValue]


@runtime_checkable
class TraceProvider(Protocol):
    def trace(
        self,
        name: str,
        *,
        metadata: TraceMetadata | None = None,
    ) -> AbstractAsyncContextManager[None]:
        ...

    def span(
        self,
        name: str,
        *,
        metadata: TraceMetadata | None = None,
    ) -> AbstractAsyncContextManager[None]:
        ...