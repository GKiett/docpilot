from collections.abc import Sequence

from src.domain.chat import ChatStatus
from src.services.ports.cache import (
    CacheEntry,
    CacheMetadata,
    CacheRepository,
    SemanticCacheMatch,
)


class FakeCacheRepository:
    async def get_exact(
        self,
        key: str,
    ) -> CacheEntry | None:
        return None

    async def set_exact(
        self,
        key: str,
        entry: CacheEntry,
        *,
        ttl_seconds: int,
    ) -> None:
        return None

    async def search_semantic(
        self,
        query_vector: Sequence[float],
        *,
        threshold: float,
        metadata: CacheMetadata,
    ) -> SemanticCacheMatch | None:
        return None

    async def set_semantic(
        self,
        key: str,
        query_vector: Sequence[float],
        entry: CacheEntry,
        *,
        metadata: CacheMetadata,
        ttl_seconds: int,
    ) -> None:
        return None

    async def delete_namespace(
        self,
        namespace: str,
    ) -> int:
        return 0


def test_fake_cache_repository_satisfies_protocol() -> None:
    repository = FakeCacheRepository()

    assert isinstance(repository, CacheRepository)


def test_object_missing_cache_methods_does_not_satisfy_protocol() -> None:
    class InvalidCacheRepository:
        async def get_exact(
            self,
            key: str,
        ) -> CacheEntry | None:
            return None

    repository = InvalidCacheRepository()

    assert not isinstance(repository, CacheRepository)


def test_cache_entry_does_not_store_request_specific_ids() -> None:
    entry = CacheEntry(
        status=ChatStatus.COMPLETED,
        answer="FastAPI supports dependency injection.",
        citations=(),
        model="docpilot-chat-fast",
    )

    assert entry.answer == "FastAPI supports dependency injection."
    assert not hasattr(entry, "request_id")
    assert not hasattr(entry, "session_id")


def test_semantic_cache_match_stores_similarity() -> None:
    entry = CacheEntry(
        status=ChatStatus.INSUFFICIENT_CONTEXT,
        answer="Insufficient context.",
        citations=(),
    )

    match = SemanticCacheMatch(
        entry=entry,
        similarity=0.92,
    )

    assert match.entry == entry
    assert match.similarity == 0.92