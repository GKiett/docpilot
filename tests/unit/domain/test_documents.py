import pytest

from src.domain.documents import Document, DocumentChunk, RetrievedChunk


def make_chunk() -> DocumentChunk:
    return DocumentChunk(
        chunk_id="chunk-001",
        document_id="doc-001",
        content="FastAPI supports dependency injection.",
        dataset="technical-docs",
        product="fastapi",
        product_version="indexed-version",
        language="en",
        chunk_index=0,
        title="Dependencies",
        source_url="https://example.com/fastapi/dependencies",
        section_path=(
            "Tutorial",
            "Dependencies",
        ),
    )


def test_document_can_be_created() -> None:
    document = Document(
        document_id="doc-001",
        content="# Dependencies\n\nFastAPI supports dependencies.",
        dataset="technical-docs",
        product="fastapi",
        product_version="indexed-version",
        language="en",
        title="FastAPI Dependencies",
        source_url="https://example.com/fastapi/dependencies",
        checksum="checksum-001",
    )

    assert document.document_id == "doc-001"
    assert document.product == "fastapi"
    assert document.language == "en"


def test_document_rejects_blank_document_id() -> None:
    with pytest.raises(ValueError, match="document_id must not be blank"):
        Document(
            document_id="   ",
            content="Some content",
            dataset="technical-docs",
            product="fastapi",
            product_version="indexed-version",
            language="en",
        )


def test_document_chunk_preserves_section_metadata() -> None:
    chunk = make_chunk()

    assert chunk.chunk_id == "chunk-001"
    assert chunk.document_id == "doc-001"
    assert chunk.chunk_index == 0
    assert chunk.section_path == (
        "Tutorial",
        "Dependencies",
    )


def test_document_chunk_rejects_negative_chunk_index() -> None:
    with pytest.raises(
        ValueError,
        match="chunk_index must be greater than or equal to 0",
    ):
        DocumentChunk(
            chunk_id="chunk-001",
            document_id="doc-001",
            content="FastAPI dependency content.",
            dataset="technical-docs",
            product="fastapi",
            product_version="indexed-version",
            language="en",
            chunk_index=-1,
        )


def test_retrieved_chunk_accepts_normalized_score() -> None:
    retrieved_chunk = RetrievedChunk(
        chunk=make_chunk(),
        score=0.89,
    )

    assert retrieved_chunk.score == pytest.approx(0.89)
    assert retrieved_chunk.chunk.chunk_id == "chunk-001"


def test_retrieved_chunk_rejects_score_above_one() -> None:
    with pytest.raises(
        ValueError,
        match="score must be between 0.0 and 1.0",
    ):
        RetrievedChunk(
            chunk=make_chunk(),
            score=1.1,
        )