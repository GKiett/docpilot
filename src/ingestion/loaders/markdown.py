from pathlib import Path

from src.ingestion.loaders.base import (
    LoaderContext,
    LoadResult,
    load_local_text_document,
    validate_supported_file,
)


class MarkdownLoader:
    supported_suffixes = frozenset(
        {
            ".md",
            ".markdown",
        }
    )

    def load(
        self,
        path: Path,
        context: LoaderContext,
    ) -> LoadResult:
        validate_supported_file(
            path,
            self.supported_suffixes,
        )

        return load_local_text_document(
            path,
            context,
        )