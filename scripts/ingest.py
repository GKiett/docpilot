import argparse
from collections.abc import Sequence
from pathlib import Path

from src.ingestion.artifacts import write_processed_artifacts
from src.ingestion.chunking import StructureAwareChunker
from src.ingestion.pipeline import LocalIngestionPipeline

DEFAULT_MAX_TOKENS = 350
DEFAULT_OVERLAP_TOKENS = 50


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run the DocPilot local Markdown/TXT ingestion pipeline."
        )
    )

    parser.add_argument(
        "--source",
        type=Path,
        required=True,
        help="Directory containing raw Markdown/TXT documents.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Directory where processed artifacts are written.",
    )

    parser.add_argument(
        "--dataset",
        required=True,
        help="Dataset name, for example technical-docs.",
    )

    parser.add_argument(
        "--product",
        required=True,
        help="Product name, for example fastapi or docker.",
    )

    parser.add_argument(
        "--product-version",
        required=True,
        help="Indexed product version.",
    )

    parser.add_argument(
        "--language",
        required=True,
        help="Document language code, for example en or vi.",
    )

    parser.add_argument(
        "--max-tokens",
        type=int,
        default=DEFAULT_MAX_TOKENS,
        help=(
            "Maximum lexical-token budget per chunk. "
            f"Default: {DEFAULT_MAX_TOKENS}."
        ),
    )

    parser.add_argument(
        "--overlap-tokens",
        type=int,
        default=DEFAULT_OVERLAP_TOKENS,
        help=(
            "Plain-text overlap between adjacent chunks. "
            f"Default: {DEFAULT_OVERLAP_TOKENS}."
        ),
    )

    return parser


def main(
    argv: Sequence[str] | None = None,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        chunker = StructureAwareChunker(
            max_tokens=args.max_tokens,
            overlap_tokens=args.overlap_tokens,
        )

        pipeline = LocalIngestionPipeline(
            chunker=chunker,
        )

        result = pipeline.run(
            args.source,
            dataset=args.dataset,
            product=args.product,
            product_version=args.product_version,
            language=args.language,
        )

        artifact_paths = write_processed_artifacts(
            result,
            args.output,
            dataset=args.dataset,
            product=args.product,
            product_version=args.product_version,
            language=args.language,
        )

    except (OSError, ValueError) as exc:
        print(
            f"ingestion_error={exc}"
        )
        return 1

    print(
        f"documents={len(result.documents)}"
    )
    print(
        f"chunks={len(result.chunks)}"
    )
    print(
        f"skipped={len(result.skipped)}"
    )

    print(
        f"documents_artifact={artifact_paths.documents_path}"
    )
    print(
        f"chunks_artifact={artifact_paths.chunks_path}"
    )
    print(
        f"manifest_artifact={artifact_paths.manifest_path}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())