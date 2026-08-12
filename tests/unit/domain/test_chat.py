from datetime import UTC, datetime

import pytest

from src.domain.chat import (
    ChatMessage,
    ChatRequest,
    ChatResult,
    ChatSession,
    ChatStatus,
    MessageRole,
)
from src.domain.citations import Citation


def make_citation() -> Citation:
    return Citation(
        chunk_id="chunk-001",
        retrieval_score=0.89,
        title="FastAPI Dependencies",
        source_url="https://example.com/fastapi/dependencies",
        section="Declare the dependency",
    )


def test_chat_request_can_be_created_without_session_id() -> None:
    request = ChatRequest(
        query="FastAPI Depends hoạt động như thế nào?",
        dataset="technical-docs",
    )

    assert request.query == "FastAPI Depends hoạt động như thế nào?"
    assert request.dataset == "technical-docs"
    assert request.session_id is None


def test_chat_request_rejects_blank_query() -> None:
    with pytest.raises(
        ValueError,
        match="query must not be blank",
    ):
        ChatRequest(
            query="   ",
            dataset="technical-docs",
        )


def test_chat_session_accepts_timezone_aware_timestamps() -> None:
    created_at = datetime(
        2026,
        8,
        12,
        10,
        0,
        tzinfo=UTC,
    )
    updated_at = datetime(
        2026,
        8,
        12,
        10,
        5,
        tzinfo=UTC,
    )

    session = ChatSession(
        session_id="session-123",
        created_at=created_at,
        updated_at=updated_at,
    )

    assert session.session_id == "session-123"
    assert session.updated_at > session.created_at


def test_chat_session_rejects_naive_timestamp() -> None:
    naive_datetime = datetime(2026, 8, 12, 10, 0)

    with pytest.raises(
        ValueError,
        match="created_at must be timezone-aware",
    ):
        ChatSession(
            session_id="session-123",
            created_at=naive_datetime,
            updated_at=naive_datetime,
        )


def test_assistant_message_can_store_structured_citations() -> None:
    message = ChatMessage(
        message_id="message-001",
        session_id="session-123",
        role=MessageRole.ASSISTANT,
        content="FastAPI supports dependency injection.",
        created_at=datetime.now(UTC),
        citations=(make_citation(),),
    )

    assert message.role is MessageRole.ASSISTANT
    assert len(message.citations) == 1
    assert message.citations[0].chunk_id == "chunk-001"


def test_user_message_rejects_citations() -> None:
    with pytest.raises(
        ValueError,
        match="user messages must not contain citations",
    ):
        ChatMessage(
            message_id="message-001",
            session_id="session-123",
            role=MessageRole.USER,
            content="What is FastAPI Depends?",
            created_at=datetime.now(UTC),
            citations=(make_citation(),),
        )


def test_completed_chat_result_requires_citation() -> None:
    with pytest.raises(
        ValueError,
        match="completed chat result must contain citations",
    ):
        ChatResult(
            status=ChatStatus.COMPLETED,
            answer="FastAPI supports dependency injection.",
            session_id="session-123",
            request_id="req-123",
        )


def test_completed_chat_result_can_be_created_with_citation() -> None:
    result = ChatResult(
        status=ChatStatus.COMPLETED,
        answer="FastAPI supports dependency injection.",
        session_id="session-123",
        request_id="req-123",
        citations=(make_citation(),),
        model="docpilot-chat-fast",
    )

    assert result.status is ChatStatus.COMPLETED
    assert len(result.citations) == 1
    assert result.model == "docpilot-chat-fast"


def test_insufficient_context_result_has_no_citations() -> None:
    result = ChatResult(
        status=ChatStatus.INSUFFICIENT_CONTEXT,
        answer=(
            "Tôi chưa tìm thấy thông tin đủ tin cậy "
            "trong tài liệu đã được lập chỉ mục."
        ),
        session_id="session-123",
        request_id="req-123",
    )

    assert result.status is ChatStatus.INSUFFICIENT_CONTEXT
    assert result.citations == ()


def test_blocked_result_requires_reason_code() -> None:
    with pytest.raises(
        ValueError,
        match="blocked chat result must contain reason_code",
    ):
        ChatResult(
            status=ChatStatus.BLOCKED,
            answer="Request blocked.",
            session_id="session-123",
            request_id="req-123",
        )