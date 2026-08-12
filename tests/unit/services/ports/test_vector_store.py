from collections.abc import Mapping, Sequence

from src.domain.documents import DocumentChunk, RetrievedChunk
from src.services.ports.vector_store import (
    VectorFilters,
    VectorStore,
)


class FakeVectorStore:
    async def upsert(
        self,
        chunks: Sequence[DocumentChunk],
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        return None

    async def search(
        self,
        query_vector: Sequence[float],
        *,
        top_k: int,
        filters: VectorFilters | None = None,
    ) -> list[RetrievedChunk]:
        return []

    async def delete_document(
        self,
        document_id: str,
    ) -> None:
        return None

    async def collection_stats(
        self,
    ) -> Mapping[str, int]:
        return {
            "document_count": 0,
            "chunk_count": 0,
        }


def test_fake_vector_store_satisfies_protocol() -> None:
    vector_store = FakeVectorStore()

    assert isinstance(vector_store, VectorStore)


def test_object_missing_vector_store_method_does_not_satisfy_protocol() -> None:
    class InvalidVectorStore:
        async def search(
            self,
            query_vector: Sequence[float],
            *,
            top_k: int,
            filters: VectorFilters | None = None,
        ) -> list[RetrievedChunk]:
            return []

    vector_store = InvalidVectorStore()

    assert not isinstance(vector_store, VectorStore)