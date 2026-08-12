from dataclasses import dataclass, field

type MetadataValue = str | int | float | bool | None


def _require_non_blank(field_name: str, value: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must not be blank")


@dataclass(frozen=True, slots=True)
class Document:
    document_id: str
    content: str
    dataset: str
    product: str
    product_version: str
    language: str
    title: str | None = None
    source_url: str | None = None
    checksum: str | None = None
    metadata: dict[str, MetadataValue] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require_non_blank("document_id", self.document_id)
        _require_non_blank("content", self.content)
        _require_non_blank("dataset", self.dataset)
        _require_non_blank("product", self.product)
        _require_non_blank("product_version", self.product_version)
        _require_non_blank("language", self.language)


@dataclass(frozen=True, slots=True)
class DocumentChunk:
    chunk_id: str
    document_id: str
    content: str
    dataset: str
    product: str
    product_version: str
    language: str
    chunk_index: int
    title: str | None = None
    source_url: str | None = None
    section_path: tuple[str, ...] = ()
    page_number: int | None = None
    metadata: dict[str, MetadataValue] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require_non_blank("chunk_id", self.chunk_id)
        _require_non_blank("document_id", self.document_id)
        _require_non_blank("content", self.content)
        _require_non_blank("dataset", self.dataset)
        _require_non_blank("product", self.product)
        _require_non_blank("product_version", self.product_version)
        _require_non_blank("language", self.language)

        if self.chunk_index < 0:
            raise ValueError("chunk_index must be greater than or equal to 0")

        if self.page_number is not None and self.page_number < 1:
            raise ValueError("page_number must be greater than or equal to 1")

        if any(not section.strip() for section in self.section_path):
            raise ValueError("section_path entries must not be blank")


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    chunk: DocumentChunk
    score: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("score must be between 0.0 and 1.0")