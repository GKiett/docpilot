from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Protocol

from src.domain.documents import Document

EMPTY_FILE_REASON = "empty_file"


def _require_non_blank(field_name: str, value: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must not be blank")


@dataclass(frozen=True, slots=True)
class LoaderContext:
    source_root: Path
    dataset: str
    product: str
    product_version: str
    language: str

    def __post_init__(self) -> None:
        _require_non_blank("dataset", self.dataset)
        _require_non_blank("product", self.product)
        _require_non_blank("product_version", self.product_version)
        _require_non_blank("language", self.language)


@dataclass(frozen=True, slots=True)
class LoadResult:
    source_path: Path
    document: Document | None = None
    skip_reason: str | None = None

    def __post_init__(self) -> None:
        if self.document is None and self.skip_reason is None:
            raise ValueError(
                "load result must contain either document or skip_reason"
            )

        if self.document is not None and self.skip_reason is not None:
            raise ValueError(
                "load result cannot contain both document and skip_reason"
            )

        if self.skip_reason is not None:
            _require_non_blank("skip_reason", self.skip_reason)

    @property
    def skipped(self) -> bool:
        return self.document is None


class DocumentLoader(Protocol):
    supported_suffixes: frozenset[str]

    def load(
        self,
        path: Path,
        context: LoaderContext,
    ) -> LoadResult:
        ...


def canonical_local_source(
    path: Path,
    source_root: Path,
) -> str:
    resolved_path = path.resolve()
    resolved_root = source_root.resolve()

    try:
        relative_path = resolved_path.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(
            "source path must be inside source_root"
        ) from exc

    return relative_path.as_posix()


def build_document_id(
    canonical_source: str,
    product_version: str,
) -> str:
    payload = f"{canonical_source}\n{product_version}".encode()
    digest = sha256(payload).hexdigest()

    return f"doc_{digest}"


def build_checksum(content: str) -> str:
    return sha256(content.encode("utf-8")).hexdigest()


def load_local_text_document(
    path: Path,
    context: LoaderContext,
) -> LoadResult:
    canonical_source = canonical_local_source(
        path,
        context.source_root,
    )

    content = path.read_text(encoding="utf-8")

    if not content.strip():
        return LoadResult(
            source_path=path,
            skip_reason=EMPTY_FILE_REASON,
        )

    document = Document(
        document_id=build_document_id(
            canonical_source,
            context.product_version,
        ),
        content=content,
        dataset=context.dataset,
        product=context.product,
        product_version=context.product_version,
        language=context.language,
        title=path.stem,
        checksum=build_checksum(content),
        metadata={
            "source_type": "local",
            "source_path": canonical_source,
            "file_extension": path.suffix.lower(),
        },
    )

    return LoadResult(
        source_path=path,
        document=document,
    )


def validate_supported_file(
    path: Path,
    supported_suffixes: frozenset[str],
) -> None:
    if not path.is_file():
        raise ValueError(f"source file does not exist: {path}")

    suffix = path.suffix.lower()

    if suffix not in supported_suffixes:
        raise ValueError(
            f"unsupported file extension: {suffix or '<none>'}"
        )