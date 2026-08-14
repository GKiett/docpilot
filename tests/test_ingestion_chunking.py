from src.domain.documents import Document
from src.ingestion.chunking import StructureAwareChunker


def create_document(
    content: str,
) -> Document:
    return Document(
        document_id="doc_test",
        content=content,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
        title="FastAPI Guide",
        source_url="https://example.com/guide",
        checksum="checksum-123",
        metadata={
            "source_type": "local",
            "source_path": "docs/guide.md",
        },
    )


def test_text_without_headings_becomes_one_chunk() -> None:
    document = create_document(
        "Docker containers isolate processes.\n"
    )

    chunks = StructureAwareChunker().chunk(document)

    assert len(chunks) == 1

    chunk = chunks[0]

    assert chunk.content == document.content
    assert chunk.section_path == ()
    assert chunk.chunk_index == 0
    assert chunk.title == document.title


def test_markdown_is_split_by_heading_structure() -> None:
    document = create_document(
        "# FastAPI\n"
        "\n"
        "Introduction.\n"
        "\n"
        "## Dependencies\n"
        "\n"
        "Use Depends.\n"
        "\n"
        "### Classes\n"
        "\n"
        "Classes can be dependencies.\n"
        "\n"
        "## Security\n"
        "\n"
        "Security utilities.\n"
    )

    chunks = StructureAwareChunker().chunk(document)

    assert len(chunks) == 4

    assert chunks[0].section_path == (
        "FastAPI",
    )

    assert chunks[1].section_path == (
        "FastAPI",
        "Dependencies",
    )

    assert chunks[2].section_path == (
        "FastAPI",
        "Dependencies",
        "Classes",
    )

    assert chunks[3].section_path == (
        "FastAPI",
        "Security",
    )


def test_heading_is_preserved_in_chunk_content() -> None:
    document = create_document(
        "# FastAPI\n"
        "\n"
        "Introduction.\n"
        "\n"
        "## Dependencies\n"
        "\n"
        "Use Depends.\n"
    )

    chunks = StructureAwareChunker().chunk(document)

    assert chunks[0].content.startswith("# FastAPI\n")
    assert chunks[1].content.startswith(
        "## Dependencies\n"
    )


def test_heading_inside_code_block_does_not_split_chunk() -> None:
    document = create_document(
        "# Example\n"
        "\n"
        "```python\n"
        "# This is Python, not a Markdown heading\n"
        "value = 1\n"
        "```\n"
        "\n"
        "## Result\n"
        "\n"
        "Done.\n"
    )

    chunks = StructureAwareChunker().chunk(document)

    assert len(chunks) == 2

    assert chunks[0].section_path == (
        "Example",
    )

    assert (
        "# This is Python, not a Markdown heading\n"
        in chunks[0].content
    )

    assert chunks[1].section_path == (
        "Example",
        "Result",
    )


def test_chunk_indexes_are_sequential() -> None:
    document = create_document(
        "# One\n"
        "\n"
        "First.\n"
        "\n"
        "## Two\n"
        "\n"
        "Second.\n"
        "\n"
        "## Three\n"
        "\n"
        "Third.\n"
    )

    chunks = StructureAwareChunker().chunk(document)

    assert [
        chunk.chunk_index
        for chunk in chunks
    ] == [0, 1, 2]


def test_chunk_ids_are_deterministic() -> None:
    document = create_document(
        "# FastAPI\n"
        "\n"
        "Introduction.\n"
        "\n"
        "## Dependencies\n"
        "\n"
        "Use Depends.\n"
    )

    chunker = StructureAwareChunker()

    first = chunker.chunk(document)
    second = chunker.chunk(document)

    assert [
        chunk.chunk_id
        for chunk in first
    ] == [
        chunk.chunk_id
        for chunk in second
    ]

def test_chunks_preserve_document_metadata() -> None:
    document = create_document(
        "# FastAPI\n"
        "\n"
        "Introduction.\n"
    )

    chunks = StructureAwareChunker().chunk(document)

    chunk = chunks[0]

    assert chunk.document_id == document.document_id
    assert chunk.dataset == document.dataset
    assert chunk.product == document.product
    assert chunk.product_version == document.product_version
    assert chunk.language == document.language
    assert chunk.source_url == document.source_url

    assert (
        chunk.metadata["source_path"]
        == "docs/guide.md"
    )

    assert (
        chunk.metadata["document_checksum"]
        == document.checksum
    )

def test_long_section_is_split_by_token_budget() -> None:
    document = create_document(
        "# Dependencies\n"
        "\n"
        "one two three four five six seven eight "
        "nine ten eleven twelve\n"
    )

    chunker = StructureAwareChunker(
        max_tokens=6,
    )

    chunks = chunker.chunk(document)

    assert len(chunks) > 1

    for chunk in chunks:
        assert chunk.content.startswith(
            "# Dependencies\n"
        )

        assert chunk.section_path == (
            "Dependencies",
        )

def test_small_section_is_not_split() -> None:
    document = create_document(
        "# FastAPI\n"
        "\n"
        "Short section.\n"
    )

    chunks = StructureAwareChunker(
        max_tokens=100,
    ).chunk(document)

    assert len(chunks) == 1
    assert chunks[0].content == document.content


def test_large_code_block_is_not_split() -> None:
    document = create_document(
        "# Example\n"
        "\n"
        "```python\n"
        "value_one = 1\n"
        "value_two = 2\n"
        "value_three = 3\n"
        "value_four = 4\n"
        "```\n"
    )

    chunks = StructureAwareChunker(
        max_tokens=4,
    ).chunk(document)

    code_chunks = [
        chunk
        for chunk in chunks
        if "```python" in chunk.content
    ]

    assert len(code_chunks) == 1

    assert (
        "value_one = 1\n"
        "value_two = 2\n"
        "value_three = 3\n"
        "value_four = 4\n"
        in code_chunks[0].content
    )

    assert code_chunks[0].content.count("```") == 2


def test_long_section_chunk_ids_are_deterministic() -> None:
    document = create_document(
        "# Dependencies\n"
        "\n"
        "one two three four five six seven eight "
        "nine ten eleven twelve\n"
    )

    chunker = StructureAwareChunker(
        max_tokens=6,
    )

    first = chunker.chunk(document)
    second = chunker.chunk(document)

    assert [
        chunk.chunk_id
        for chunk in first
    ] == [
        chunk.chunk_id
        for chunk in second
    ]

def test_plain_text_chunks_have_configured_overlap() -> None:
    document = create_document(
        "# Dependencies\n"
        "\n"
        "one two three four five six seven eight "
        "nine ten\n"
    )

    chunks = StructureAwareChunker(
        max_tokens=6,
        overlap_tokens=2,
    ).chunk(document)

    assert len(chunks) > 1

    bodies = [
        chunk.content.removeprefix(
            "# Dependencies\n"
        ).split()
        for chunk in chunks
    ]

    for previous, current in zip(
        bodies,
        bodies[1:],
        strict=False,
    ):
        assert previous[-2:] == current[:2]

def test_overlap_does_not_cross_code_block() -> None:
    document = create_document(
        "# Example\n"
        "\n"
        "one two three four five six\n"
        "\n"
        "```python\n"
        "value = 1\n"
        "```\n"
        "\n"
        "seven eight nine ten eleven twelve\n"
    )

    chunks = StructureAwareChunker(
        max_tokens=6,
        overlap_tokens=2,
    ).chunk(document)

    code_indexes = [
        index
        for index, chunk in enumerate(chunks)
        if "```python" in chunk.content
    ]

    assert len(code_indexes) == 1

    code_index = code_indexes[0]

    assert code_index > 0
    assert code_index < len(chunks) - 1

    chunk_after_code = chunks[
        code_index + 1
    ].content

    assert "five six" not in chunk_after_code
    assert "seven eight" in chunk_after_code

def test_overlap_chunk_ids_are_deterministic() -> None:
    document = create_document(
        "# Dependencies\n"
        "\n"
        "one two three four five six seven eight "
        "nine ten eleven twelve\n"
    )

    chunker = StructureAwareChunker(
        max_tokens=6,
        overlap_tokens=2,
    )

    first = chunker.chunk(document)
    second = chunker.chunk(document)

    assert [
        chunk.chunk_id
        for chunk in first
    ] == [
        chunk.chunk_id
        for chunk in second
    ]