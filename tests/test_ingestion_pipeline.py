from pathlib import Path

from src.ingestion.chunking import StructureAwareChunker
from src.ingestion.loaders.base import EMPTY_FILE_REASON
from src.ingestion.pipeline import LocalIngestionPipeline


def create_pipeline() -> LocalIngestionPipeline:
    return LocalIngestionPipeline(
        chunker=StructureAwareChunker(
            max_tokens=100,
            overlap_tokens=10,
        )
    )


def run_pipeline(
    source_root: Path,
) -> object:
    return create_pipeline().run(
        source_root,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
    )


def test_pipeline_loads_markdown_and_text_files(
    tmp_path: Path,
) -> None:
    markdown = tmp_path / "guide.md"
    text = tmp_path / "notes.txt"

    markdown.write_text(
        "# FastAPI\r\n\r\n\r\nDependencies.\r\n",
        encoding="utf-8",
    )

    text.write_text(
        "Docker container basics.",
        encoding="utf-8",
    )

    result = create_pipeline().run(
        tmp_path,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
    )

    assert len(result.documents) == 2
    assert len(result.chunks) == 2
    assert result.skipped == ()

    assert (
        result.documents[0].content
        == "# FastAPI\n\nDependencies.\n"
    )


def test_pipeline_discovers_supported_files_recursively(
    tmp_path: Path,
) -> None:
    nested = tmp_path / "docs" / "tutorial"
    nested.mkdir(parents=True)

    (tmp_path / "root.txt").write_text(
        "Root document.",
        encoding="utf-8",
    )

    (nested / "guide.md").write_text(
        "# Guide\n",
        encoding="utf-8",
    )

    result = create_pipeline().run(
        tmp_path,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
    )

    source_paths = [
        document.metadata["source_path"]
        for document in result.documents
    ]

    assert source_paths == [
        "docs/tutorial/guide.md",
        "root.txt",
    ]


def test_pipeline_records_empty_file_skip_reason(
    tmp_path: Path,
) -> None:
    (tmp_path / "empty.txt").write_text(
        "   \n\n",
        encoding="utf-8",
    )

    (tmp_path / "valid.md").write_text(
        "# Valid\n",
        encoding="utf-8",
    )

    result = create_pipeline().run(
        tmp_path,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
    )

    assert len(result.documents) == 1
    assert len(result.skipped) == 1

    skipped = result.skipped[0]

    assert skipped.source_path == "empty.txt"
    assert skipped.reason == EMPTY_FILE_REASON


def test_pipeline_ignores_unsupported_files(
    tmp_path: Path,
) -> None:
    (tmp_path / "guide.md").write_text(
        "# Guide\n",
        encoding="utf-8",
    )

    (tmp_path / "manual.pdf").write_bytes(
        b"fake-pdf"
    )

    result = create_pipeline().run(
        tmp_path,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
    )

    assert len(result.documents) == 1
    assert len(result.chunks) == 1
    assert result.skipped == ()


def test_pipeline_is_deterministic_across_reruns(
    tmp_path: Path,
) -> None:
    (tmp_path / "guide.md").write_text(
        (
            "# FastAPI\n\n"
            "one two three four five six seven "
            "eight nine ten eleven twelve\n"
        ),
        encoding="utf-8",
    )

    pipeline = LocalIngestionPipeline(
        chunker=StructureAwareChunker(
            max_tokens=6,
            overlap_tokens=2,
        )
    )

    first = pipeline.run(
        tmp_path,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
    )

    second = pipeline.run(
        tmp_path,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="en",
    )

    assert [
        document.document_id
        for document in first.documents
    ] == [
        document.document_id
        for document in second.documents
    ]

    assert [
        chunk.chunk_id
        for chunk in first.chunks
    ] == [
        chunk.chunk_id
        for chunk in second.chunks
    ]


def test_pipeline_rejects_missing_source_directory(
    tmp_path: Path,
) -> None:
    missing_source = tmp_path / "missing"

    pipeline = create_pipeline()

    try:
        pipeline.run(
            missing_source,
            dataset="technical-docs",
            product="fastapi",
            product_version="v1",
            language="en",
        )
    except ValueError as exc:
        assert "source directory does not exist" in str(exc)
    else:
        raise AssertionError(
            "expected missing source directory to fail"
        )