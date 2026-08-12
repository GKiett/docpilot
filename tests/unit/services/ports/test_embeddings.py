from src.services.ports.embeddings import EmbeddingProvider


class FakeEmbeddingProvider:
    async def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        return [[float(index)] for index, _ in enumerate(texts)]

    async def embed_query(
        self,
        query: str,
    ) -> list[float]:
        return [float(len(query))]


def test_fake_embedding_provider_satisfies_protocol() -> None:
    provider = FakeEmbeddingProvider()

    assert isinstance(provider, EmbeddingProvider)


def test_object_missing_embedding_method_does_not_satisfy_protocol() -> None:
    class InvalidEmbeddingProvider:
        async def embed_query(
            self,
            query: str,
        ) -> list[float]:
            return [float(len(query))]

    provider = InvalidEmbeddingProvider()

    assert not isinstance(provider, EmbeddingProvider)