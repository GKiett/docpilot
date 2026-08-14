from pathlib import Path

import pytest

from src.ingestion.loaders import (
    LoaderContext,
    MarkdownLoader,
    TextLoader,
)
from src.ingestion.loaders.base import EMPTY_FILE_REASON


def create_context(source_root: Path) -> LoaderContext:
    return LoaderContext(
        source_root=source_root,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
    )


def test_markdown_loader_preserves_source_content(
    tmp_path: Path,
) -> None:
    source = tmp_path / "guide.md"

    content = (
        "# Dependencies\n\n"
        "Use `Depends`.\n\n"
        "```python\n"
        "from fastapi import Depends\n"
        "```\n"
    )

    source.write_text(content, encoding="utf-8")

    result = MarkdownLoader().load(
        source,
        create_context(tmp_path),
    )

    assert result.skipped is False
    assert result.document is not None
    assert result.document.content == content
    assert result.document.title == "guide"
    assert result.document.metadata["source_path"] == "guide.md"


def test_text_loader_reads_utf8_content(
    tmp_path: Path,
) -> None:
    source = tmp_path / "docker.txt"
    content = "Docker container có filesystem riêng."

    source.write_text(content, encoding="utf-8")

    context = LoaderContext(
        source_root=tmp_path,
        dataset="technical-docs",
        product="docker",
        product_version="v1",
        language="vi",
    )

    result = TextLoader().load(
        source,
        context,
    )

    assert result.skipped is False
    assert result.document is not None
    assert result.document.content == content
    assert result.document.language == "vi"
    assert result.document.product == "docker"


def test_document_id_is_deterministic(
    tmp_path: Path,
) -> None:
    source = tmp_path / "docs" / "guide.md"
    source.parent.mkdir()

    source.write_text(
        "# Guide",
        encoding="utf-8",
    )

    loader = MarkdownLoader()
    context = create_context(tmp_path)

    first = loader.load(
        source,
        context,
    )
    second = loader.load(
        source,
        context,
    )

    assert first.document is not None
    assert second.document is not None

    assert (
        first.document.document_id
        == second.document.document_id
    )
    assert first.document.checksum == second.document.checksum


def test_document_id_does_not_depend_on_absolute_root(
    tmp_path: Path,
) -> None:
    first_root = tmp_path / "first"
    second_root = tmp_path / "second"

    first_source = first_root / "docs" / "guide.md"
    second_source = second_root / "docs" / "guide.md"

    first_source.parent.mkdir(parents=True)
    second_source.parent.mkdir(parents=True)

    first_source.write_text(
        "# Guide",
        encoding="utf-8",
    )
    second_source.write_text(
        "# Guide",
        encoding="utf-8",
    )

    loader = MarkdownLoader()

    first = loader.load(
        first_source,
        create_context(first_root),
    )
    second = loader.load(
        second_source,
        create_context(second_root),
    )

    assert first.document is not None
    assert second.document is not None

    assert (
        first.document.document_id
        == second.document.document_id
    )


def test_checksum_changes_when_content_changes(
    tmp_path: Path,
) -> None:
    source = tmp_path / "guide.md"

    loader = MarkdownLoader()
    context = create_context(tmp_path)

    source.write_text(
        "# Version one",
        encoding="utf-8",
    )

    first = loader.load(
        source,
        context,
    )

    source.write_text(
        "# Version two",
        encoding="utf-8",
    )

    second = loader.load(
        source,
        context,
    )

    assert first.document is not None
    assert second.document is not None

    assert (
        first.document.document_id
        == second.document.document_id
    )
    assert first.document.checksum != second.document.checksum


def test_empty_file_is_skipped_with_reason(
    tmp_path: Path,
) -> None:
    source = tmp_path / "empty.txt"

    source.write_text(
        "   \n\n",
        encoding="utf-8",
    )

    result = TextLoader().load(
        source,
        create_context(tmp_path),
    )

    assert result.skipped is True
    assert result.document is None
    assert result.skip_reason == EMPTY_FILE_REASON


def test_loader_rejects_unsupported_extension(
    tmp_path: Path,
) -> None:
    source = tmp_path / "guide.pdf"
    source.write_bytes(b"fake-pdf")

    with pytest.raises(
        ValueError,
        match="unsupported file extension",
    ):
        MarkdownLoader().load(
            source,
            create_context(tmp_path),
        )