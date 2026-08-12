from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from src.domain.chat import ChatStatus
from src.domain.citations import Citation

type CacheMetadataValue = str | int | float | bool
type CacheMetadata = Mapping[str, CacheMetadataValue]


@dataclass(frozen=True, slots=True)
class CacheEntry:
    status: ChatStatus
    answer: str
    citations: tuple[Citation, ...]
    model: str | None = None


@dataclass(frozen=True, slots=True)
class SemanticCacheMatch:
    entry: CacheEntry
    similarity: float


@runtime_checkable
class CacheRepository(Protocol):
    async def get_exact(
        self,
        key: str,
    ) -> CacheEntry | None:
        ...

    async def set_exact(
        self,
        key: str,
        entry: CacheEntry,
        *,
        ttl_seconds: int,
    ) -> None:
        ...

    async def search_semantic(
        self,
        query_vector: Sequence[float],
        *,
        threshold: float,
        metadata: CacheMetadata,
    ) -> SemanticCacheMatch | None:
        ...

    async def set_semantic(
        self,
        key: str,
        query_vector: Sequence[float],
        entry: CacheEntry,
        *,
        metadata: CacheMetadata,
        ttl_seconds: int,
    ) -> None:
        ...

    async def delete_namespace(
        self,
        namespace: str,
    ) -> int:
        ...