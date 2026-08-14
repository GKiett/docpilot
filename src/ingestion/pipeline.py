from dataclasses import dataclass
from pathlib import Path

from src.domain.documents import Document, DocumentChunk
from src.ingestion.chunking import StructureAwareChunker
from src.ingestion.loaders import LoaderContext, MarkdownLoader, TextLoader
from src.ingestion.loaders.base import DocumentLoader
from src.ingestion.normalizer import normalize_document


@dataclass(frozen=True, slots=True)
class SkippedSource:
    source_path: str
    reason: str


@dataclass(frozen=True, slots=True)
class IngestionPipelineResult:
    documents: tuple[Document, ...]
    chunks: tuple[DocumentChunk, ...]
    skipped: tuple[SkippedSource, ...]


class LocalIngestionPipeline:
    def __init__(
        self,
        chunker: StructureAwareChunker | None = None,
    ) -> None:
        self._chunker = chunker or StructureAwareChunker()

        markdown_loader = MarkdownLoader()
        text_loader = TextLoader()

        self._loaders: dict[str, DocumentLoader] = {
            suffix: markdown_loader
            for suffix in markdown_loader.supported_suffixes
        }

        self._loaders.update(
            {
                suffix: text_loader
                for suffix in text_loader.supported_suffixes
            }
        )

    def run(
        self,
        source_root: Path,
        *,
        dataset: str,
        product: str,
        product_version: str,
        language: str,
    ) -> IngestionPipelineResult:
        if not source_root.is_dir():
            raise ValueError(
                f"source directory does not exist: {source_root}"
            )

        context = LoaderContext(
            source_root=source_root,
            dataset=dataset,
            product=product,
            product_version=product_version,
            language=language,
        )

        documents: list[Document] = []
        chunks: list[DocumentChunk] = []
        skipped: list[SkippedSource] = []

        for source_path in self._discover_supported_files(
            source_root
        ):
            loader = self._loaders[
                source_path.suffix.lower()
            ]

            load_result = loader.load(
                source_path,
                context,
            )

            relative_source = (
                source_path.resolve()
                .relative_to(source_root.resolve())
                .as_posix()
            )

            if load_result.skipped:
                if load_result.skip_reason is None:
                    raise RuntimeError(
                        "skipped source is missing skip reason"
                    )

                skipped.append(
                    SkippedSource(
                        source_path=relative_source,
                        reason=load_result.skip_reason,
                    )
                )
                continue

            document = load_result.document

            if document is None:
                raise RuntimeError(
                    "loaded source is missing document"
                )

            normalized_document = normalize_document(
                document
            )

            document_chunks = self._chunker.chunk(
                normalized_document
            )

            documents.append(normalized_document)
            chunks.extend(document_chunks)

        return IngestionPipelineResult(
            documents=tuple(documents),
            chunks=tuple(chunks),
            skipped=tuple(skipped),
        )

    def _discover_supported_files(
        self,
        source_root: Path,
    ) -> list[Path]:
        supported_files = [
            path
            for path in source_root.rglob("*")
            if (
                path.is_file()
                and path.suffix.lower() in self._loaders
            )
        ]

        return sorted(
            supported_files,
            key=lambda path: (
                path.relative_to(source_root).as_posix()
            ),
        )