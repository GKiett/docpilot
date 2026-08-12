from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from src.domain.chat import ChatMessage, ChatSession


@runtime_checkable
class ChatHistoryRepository(Protocol):
    async def get_session(
        self,
        session_id: str,
    ) -> ChatSession | None:
        ...

    async def create_session(
        self,
        session: ChatSession,
    ) -> None:
        ...

    async def update_session(
        self,
        session: ChatSession,
    ) -> None:
        ...

    async def list_recent_messages(
        self,
        session_id: str,
        *,
        limit: int,
    ) -> list[ChatMessage]:
        ...

    async def append_messages(
        self,
        messages: Sequence[ChatMessage],
    ) -> None:
        ...

    async def delete_session(
        self,
        session_id: str,
    ) -> bool:
        ...