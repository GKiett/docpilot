import pytest

from src.domain.citations import Citation


def test_citation_can_be_created() -> None:
    citation = Citation(
        chunk_id="chunk-001",
        retrieval_score=0.88,
        title="FastAPI Dependencies",
        source_url="https://example.com/fastapi/dependencies",
        section="Classes as dependencies",
    )

    assert citation.chunk_id == "chunk-001"
    assert citation.retrieval_score == pytest.approx(0.88)
    assert citation.title == "FastAPI Dependencies"


def test_citation_rejects_invalid_retrieval_score() -> None:
    with pytest.raises(
        ValueError,
        match="retrieval_score must be between 0.0 and 1.0",
    ):
        Citation(
            chunk_id="chunk-001",
            retrieval_score=1.1,
        )


def test_citation_rejects_invalid_page_number() -> None:
    with pytest.raises(
        ValueError,
        match="page_number must be greater than or equal to 1",
    ):
        Citation(
            chunk_id="chunk-001",
            retrieval_score=0.88,
            page_number=0,
        )