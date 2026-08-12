from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from src.domain.citations import Citation


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class ChatStatus(StrEnum):
    COMPLETED = "completed"
    INSUFFICIENT_CONTEXT = "insufficient_context"
    BLOCKED = "blocked"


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
class ChatSession:
    session_id: str
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        _require_non_blank("session_id", self.session_id)
        _require_aware_datetime("created_at", self.created_at)
        _require_aware_datetime("updated_at", self.updated_at)

        if self.updated_at < self.created_at:
            raise ValueError(
                "updated_at must not be earlier than created_at"
            )


@dataclass(frozen=True, slots=True)
class ChatMessage:
    message_id: str
    session_id: str
    role: MessageRole
    content: str
    created_at: datetime
    citations: tuple[Citation, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        _require_non_blank("message_id", self.message_id)
        _require_non_blank("session_id", self.session_id)
        _require_non_blank("content", self.content)
        _require_aware_datetime("created_at", self.created_at)

        if not isinstance(self.role, MessageRole):
            raise ValueError("role must be a MessageRole")

        if self.role is MessageRole.USER and self.citations:
            raise ValueError(
                "user messages must not contain citations"
            )


@dataclass(frozen=True, slots=True)
class ChatRequest:
    query: str
    dataset: str
    session_id: str | None = None

    def __post_init__(self) -> None:
        _require_non_blank("query", self.query)
        _require_non_blank("dataset", self.dataset)

        if self.session_id is not None:
            _require_non_blank("session_id", self.session_id)


@dataclass(frozen=True, slots=True)
class ChatResult:
    status: ChatStatus
    answer: str
    session_id: str
    request_id: str
    citations: tuple[Citation, ...] = field(default_factory=tuple)
    model: str | None = None
    reason_code: str | None = None

    def __post_init__(self) -> None:
        _require_non_blank("answer", self.answer)
        _require_non_blank("session_id", self.session_id)
        _require_non_blank("request_id", self.request_id)

        if not isinstance(self.status, ChatStatus):
            raise ValueError("status must be a ChatStatus")

        if self.model is not None:
            _require_non_blank("model", self.model)

        if self.reason_code is not None:
            _require_non_blank("reason_code", self.reason_code)

        if self.status is ChatStatus.COMPLETED and not self.citations:
            raise ValueError(
                "completed chat result must contain citations"
            )

        if (
            self.status
            in {
                ChatStatus.INSUFFICIENT_CONTEXT,
                ChatStatus.BLOCKED,
            }
            and self.citations
        ):
            raise ValueError(
                "non-completed chat result must not contain citations"
            )

        if self.status is ChatStatus.BLOCKED and self.reason_code is None:
            raise ValueError(
                "blocked chat result must contain reason_code"
            )

        if (
            self.status is not ChatStatus.BLOCKED
            and self.reason_code is not None
        ):
            raise ValueError(
                "reason_code is only valid for blocked chat results"
            )