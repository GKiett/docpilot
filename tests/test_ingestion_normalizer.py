from src.domain.documents import Document
from src.ingestion.normalizer import (
    normalize_document,
    normalize_text,
)


def test_normalize_text_removes_bom_and_normalizes_line_endings() -> None:
    content = "\ufeff# Title\r\n\r\nBody\rNext\r\n"

    result = normalize_text(content)

    assert result == "# Title\n\nBody\nNext\n"


def test_normalize_text_collapses_extra_blank_lines() -> None:
    content = (
        "# Title\n"
        "\n"
        "\n"
        "   \n"
        "\t\n"
        "Body\n"
    )

    result = normalize_text(content)

    assert result == "# Title\n\nBody\n"


def test_normalize_text_preserves_markdown_structure() -> None:
    content = (
        "# FastAPI\n"
        "\n"
        "| Feature | Value |\n"
        "| --- | --- |\n"
        "| Async | Yes |\n"
        "\n"
        "Use `Depends`.\n"
    )

    result = normalize_text(content)

    assert "# FastAPI\n" in result
    assert "| Feature | Value |\n" in result
    assert "| --- | --- |\n" in result
    assert "| Async | Yes |\n" in result
    assert "Use `Depends`.\n" in result


def test_normalize_text_preserves_code_block_whitespace() -> None:
    content = (
        "# Example\n"
        "\n"
        "\n"
        "```python\n"
        "def example():    \n"
        "    value = 1\n"
        "\n"
        "\n"
        "    return value\n"
        "```\n"
        "\n"
        "\n"
        "Done\n"
    )

    result = normalize_text(content)

    assert (
        "```python\n"
        "def example():    \n"
        "    value = 1\n"
        "\n"
        "\n"
        "    return value\n"
        "```\n"
    ) in result

    assert result.startswith("# Example\n\n```python\n")
    assert result.endswith("```\n\nDone\n")


def test_normalize_document_preserves_document_identity_and_metadata() -> None:
    document = Document(
        document_id="doc_123",
        content="# Title\r\n\r\n\r\nBody\r\n",
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
        title="Dependencies",
        checksum="raw-checksum",
        metadata={
            "source_type": "local",
            "source_path": "docs/guide.md",
        },
    )

    result = normalize_document(document)

    assert result.content == "# Title\n\nBody\n"

    assert result.document_id == document.document_id
    assert result.dataset == document.dataset
    assert result.product == document.product
    assert result.product_version == document.product_version
    assert result.language == document.language
    assert result.title == document.title
    assert result.checksum == document.checksum
    assert result.metadata == document.metadata


def test_normalizer_produces_stable_output_when_run_twice() -> None:
    content = "# Title\r\n\r\n\r\nBody\r\n"

    first = normalize_text(content)
    second = normalize_text(first)

    assert first == second