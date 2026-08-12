from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class IngestionRunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class CorpusStatus(StrEnum):
    STAGING = "staging"
    ACTIVE = "active"
    INACTIVE = "inactive"


def _require_non_blank(field_name: str, value: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must not be blank")


def _require_aware_datetime(
    field_name: str,
    value: datetime,
) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")


@dataclass(frozen=True, slots=True)
class IngestionRun:
    run_id: str
    dataset: str
    corpus_version: str
    status: IngestionRunStatus
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    document_count: int = 0
    chunk_count: int = 0
    error_message: str | None = None

    def __post_init__(self) -> None:
        _require_non_blank("run_id", self.run_id)
        _require_non_blank("dataset", self.dataset)
        _require_non_blank("corpus_version", self.corpus_version)
        _require_aware_datetime("created_at", self.created_at)

        if not isinstance(self.status, IngestionRunStatus):
            raise ValueError("status must be an IngestionRunStatus")

        if self.started_at is not None:
            _require_aware_datetime("started_at", self.started_at)

            if self.started_at < self.created_at:
                raise ValueError(
                    "started_at must not be earlier than created_at"
                )

        if self.completed_at is not None:
            _require_aware_datetime("completed_at", self.completed_at)

            if self.started_at is None:
                raise ValueError(
                    "completed_at requires started_at"
                )

            if self.completed_at < self.started_at:
                raise ValueError(
                    "completed_at must not be earlier than started_at"
                )

        if self.document_count < 0:
            raise ValueError(
                "document_count must be greater than or equal to 0"
            )

        if self.chunk_count < 0:
            raise ValueError(
                "chunk_count must be greater than or equal to 0"
            )

        if (
            self.status is IngestionRunStatus.PENDING
            and self.started_at is not None
        ):
            raise ValueError(
                "pending ingestion run must not have started_at"
            )

        if (
            self.status is IngestionRunStatus.RUNNING
            and self.started_at is None
        ):
            raise ValueError(
                "running ingestion run must have started_at"
            )

        if (
            self.status
            in {
                IngestionRunStatus.SUCCEEDED,
                IngestionRunStatus.FAILED,
            }
            and self.completed_at is None
        ):
            raise ValueError(
                "completed ingestion run must have completed_at"
            )

        if (
            self.status is IngestionRunStatus.FAILED
            and (
                self.error_message is None
                or not self.error_message.strip()
            )
        ):
            raise ValueError(
                "failed ingestion run must contain error_message"
            )

        if (
            self.status is not IngestionRunStatus.FAILED
            and self.error_message is not None
        ):
            raise ValueError(
                "error_message is only valid for failed ingestion runs"
            )


@dataclass(frozen=True, slots=True)
class CorpusVersion:
    version: str
    dataset: str
    collection_name: str
    embedding_model: str
    status: CorpusStatus
    created_at: datetime
    source_run_id: str
    activated_at: datetime | None = None

    def __post_init__(self) -> None:
        _require_non_blank("version", self.version)
        _require_non_blank("dataset", self.dataset)
        _require_non_blank("collection_name", self.collection_name)
        _require_non_blank("embedding_model", self.embedding_model)
        _require_non_blank("source_run_id", self.source_run_id)
        _require_aware_datetime("created_at", self.created_at)

        if not isinstance(self.status, CorpusStatus):
            raise ValueError("status must be a CorpusStatus")

        if self.activated_at is not None:
            _require_aware_datetime(
                "activated_at",
                self.activated_at,
            )

            if self.activated_at < self.created_at:
                raise ValueError(
                    "activated_at must not be earlier than created_at"
                )

        if (
            self.status is CorpusStatus.STAGING
            and self.activated_at is not None
        ):
            raise ValueError(
                "staging corpus must not have activated_at"
            )

        if (
            self.status is CorpusStatus.ACTIVE
            and self.activated_at is None
        ):
            raise ValueError(
                "active corpus must have activated_at"
            )