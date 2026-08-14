import json
from hashlib import sha256
from pathlib import Path

from src.ingestion.artifacts import (
    ProcessedArtifactPaths,
    write_processed_artifacts,
)
from src.ingestion.chunking import StructureAwareChunker
from src.ingestion.pipeline import (
    IngestionPipelineResult,
    LocalIngestionPipeline,
)


def create_result(
    tmp_path: Path,
) -> IngestionPipelineResult:
    source_root = tmp_path / "raw"
    source_root.mkdir()

    (source_root / "guide.md").write_text(
        "# FastAPI\n\nDependency injection.\n",
        encoding="utf-8",
    )

    (source_root / "notes.txt").write_text(
        "Docker hỗ trợ container.\n",
        encoding="utf-8",
    )

    (source_root / "empty.txt").write_text(
        "   \n\n",
        encoding="utf-8",
    )

    pipeline = LocalIngestionPipeline(
        chunker=StructureAwareChunker(
            max_tokens=100,
            overlap_tokens=10,
        )
    )

    return pipeline.run(
        source_root,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="vi",
    )


def write_result(
    tmp_path: Path,
) -> tuple[
    IngestionPipelineResult,
    Path,
    ProcessedArtifactPaths,
]:
    result = create_result(tmp_path)

    output_dir = tmp_path / "processed"

    paths = write_processed_artifacts(
        result,
        output_dir,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="vi",
    )

    return result, output_dir, paths


def test_writer_creates_expected_artifact_files(
    tmp_path: Path,
) -> None:
    _, _, paths = write_result(tmp_path)

    assert paths.documents_path.is_file()
    assert paths.chunks_path.is_file()
    assert paths.manifest_path.is_file()

    assert paths.documents_path.name == "documents.jsonl"
    assert paths.chunks_path.name == "chunks.jsonl"
    assert paths.manifest_path.name == "manifest.json"


def test_documents_and_chunks_are_valid_jsonl(
    tmp_path: Path,
) -> None:
    result, _, paths = write_result(tmp_path)

    document_records = [
        json.loads(line)
        for line in paths.documents_path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    chunk_records = [
        json.loads(line)
        for line in paths.chunks_path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    assert len(document_records) == len(
        result.documents
    )

    assert len(chunk_records) == len(
        result.chunks
    )

    assert (
        document_records[0]["dataset"]
        == "technical-docs"
    )

    assert (
        chunk_records[0]["document_id"]
        == result.chunks[0].document_id
    )


def test_manifest_contains_counts_and_file_checksums(
    tmp_path: Path,
) -> None:
    result, _, paths = write_result(tmp_path)

    manifest = json.loads(
        paths.manifest_path.read_text(
            encoding="utf-8"
        )
    )

    assert manifest["schema_version"] == "1"

    assert manifest["counts"] == {
        "documents": len(result.documents),
        "chunks": len(result.chunks),
        "skipped": len(result.skipped),
    }

    documents_checksum = sha256(
        paths.documents_path.read_bytes()
    ).hexdigest()

    chunks_checksum = sha256(
        paths.chunks_path.read_bytes()
    ).hexdigest()

    assert (
        manifest["files"]["documents"]["sha256"]
        == documents_checksum
    )

    assert (
        manifest["files"]["chunks"]["sha256"]
        == chunks_checksum
    )


def test_writer_overwrites_instead_of_appending(
    tmp_path: Path,
) -> None:
    result, output_dir, paths = write_result(
        tmp_path
    )

    first_documents = (
        paths.documents_path.read_bytes()
    )
    first_chunks = paths.chunks_path.read_bytes()

    write_processed_artifacts(
        result,
        output_dir,
        dataset="technical-docs",
        product="fastapi",
        product_version="v1",
        language="vi",
    )

    assert (
        paths.documents_path.read_bytes()
        == first_documents
    )

    assert (
        paths.chunks_path.read_bytes()
        == first_chunks
    )

    assert len(
        paths.documents_path.read_text(
            encoding="utf-8"
        ).splitlines()
    ) == len(result.documents)

    assert len(
        paths.chunks_path.read_text(
            encoding="utf-8"
        ).splitlines()
    ) == len(result.chunks)


def test_manifest_records_skipped_sources(
    tmp_path: Path,
) -> None:
    result, _, paths = write_result(tmp_path)

    manifest = json.loads(
        paths.manifest_path.read_text(
            encoding="utf-8"
        )
    )

    assert len(result.skipped) == 1
    assert len(manifest["skipped"]) == 1

    skipped = manifest["skipped"][0]

    assert skipped["source_path"] == "empty.txt"
    assert skipped["reason"] == "empty_file"


def test_jsonl_preserves_unicode_text(
    tmp_path: Path,
) -> None:
    _, _, paths = write_result(tmp_path)

    content = paths.documents_path.read_text(
        encoding="utf-8"
    )

    assert "Docker hỗ trợ container." in content
    assert "\\u1ed7" not in content


def test_writer_leaves_no_temporary_files(
    tmp_path: Path,
) -> None:
    _, output_dir, _ = write_result(tmp_path)

    temporary_files = list(
        output_dir.glob(".*.tmp")
    )

    assert temporary_files == []