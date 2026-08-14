import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

from src.domain.documents import Document, DocumentChunk
from src.ingestion.pipeline import IngestionPipelineResult

ARTIFACT_SCHEMA_VERSION = "1"


@dataclass(frozen=True, slots=True)
class ProcessedArtifactPaths:
    documents_path: Path
    chunks_path: Path
    manifest_path: Path


def _to_json(payload: object) -> str:
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _serialize_jsonl(
    items: tuple[Document | DocumentChunk, ...],
) -> str:
    return "".join(
        f"{_to_json(asdict(item))}\n"
        for item in items
    )


def _content_checksum(content: str) -> str:
    return sha256(content.encode()).hexdigest()


def _write_atomic(
    path: Path,
    content: str,
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = path.with_name(
        f".{path.name}.tmp"
    )

    try:
        with temporary_path.open(
            "w",
            encoding="utf-8",
            newline="\n",
        ) as file:
            file.write(content)

        temporary_path.replace(path)

    finally:
        temporary_path.unlink(
            missing_ok=True
        )


def write_processed_artifacts(
    result: IngestionPipelineResult,
    output_dir: Path,
    *,
    dataset: str,
    product: str,
    product_version: str,
    language: str,
) -> ProcessedArtifactPaths:
    documents_path = output_dir / "documents.jsonl"
    chunks_path = output_dir / "chunks.jsonl"
    manifest_path = output_dir / "manifest.json"

    documents_content = _serialize_jsonl(
        result.documents
    )
    chunks_content = _serialize_jsonl(
        result.chunks
    )

    manifest = {
        "schema_version": ARTIFACT_SCHEMA_VERSION,
        "dataset": dataset,
        "product": product,
        "product_version": product_version,
        "language": language,
        "counts": {
            "documents": len(result.documents),
            "chunks": len(result.chunks),
            "skipped": len(result.skipped),
        },
        "files": {
            "documents": {
                "name": documents_path.name,
                "sha256": _content_checksum(
                    documents_content
                ),
            },
            "chunks": {
                "name": chunks_path.name,
                "sha256": _content_checksum(
                    chunks_content
                ),
            },
        },
        "skipped": [
            asdict(skipped)
            for skipped in result.skipped
        ],
    }

    manifest_content = (
        json.dumps(
            manifest,
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
        + "\n"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Manifest đóng vai trò completion marker.
    # Nếu quá trình ghi bị lỗi giữa chừng thì không để
    # manifest cũ báo nhầm rằng bộ artifact mới đã hoàn tất.
    manifest_path.unlink(
        missing_ok=True
    )

    _write_atomic(
        documents_path,
        documents_content,
    )

    _write_atomic(
        chunks_path,
        chunks_content,
    )

    # Ghi manifest cuối cùng.
    _write_atomic(
        manifest_path,
        manifest_content,
    )

    return ProcessedArtifactPaths(
        documents_path=documents_path,
        chunks_path=chunks_path,
        manifest_path=manifest_path,
    )