from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Citation:
    chunk_id: str
    retrieval_score: float
    title: str | None = None
    source_url: str | None = None
    section: str | None = None
    page_number: int | None = None

    def __post_init__(self) -> None:
        if not self.chunk_id.strip():
            raise ValueError("chunk_id must not be blank")

        if not 0.0 <= self.retrieval_score <= 1.0:
            raise ValueError(
                "retrieval_score must be between 0.0 and 1.0"
            )

        if self.page_number is not None and self.page_number < 1:
            raise ValueError(
                "page_number must be greater than or equal to 1"
            )

        if self.title is not None and not self.title.strip():
            raise ValueError("title must not be blank when provided")

        if self.source_url is not None and not self.source_url.strip():
            raise ValueError(
                "source_url must not be blank when provided"
            )

        if self.section is not None and not self.section.strip():
            raise ValueError(
                "section must not be blank when provided"
            )