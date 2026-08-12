from collections.abc import Mapping, Sequence
from typing import Protocol, runtime_checkable

from src.domain.documents import DocumentChunk, RetrievedChunk

type VectorFilterValue = str | int | float | bool
type VectorFilters = Mapping[str, VectorFilterValue]


@runtime_checkable
class VectorStore(Protocol):
    async def upsert(
        self,
        chunks: Sequence[DocumentChunk],
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        ...

    async def search(
        self,
        query_vector: Sequence[float],
        *,
        top_k: int,
        filters: VectorFilters | None = None,
    ) -> list[RetrievedChunk]:
        ...

    async def delete_document(
        self,
        document_id: str,
    ) -> None:
        ...

    async def collection_stats(
        self,
    ) -> Mapping[str, int]:
        ...