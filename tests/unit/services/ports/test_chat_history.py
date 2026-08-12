from collections.abc import Sequence

from src.domain.chat import ChatMessage, ChatSession
from src.services.ports.chat_history import ChatHistoryRepository


class FakeChatHistoryRepository:
    async def get_session(
        self,
        session_id: str,
    ) -> ChatSession | None:
        return None

    async def create_session(
        self,
        session: ChatSession,
    ) -> None:
        return None

    async def update_session(
        self,
        session: ChatSession,
    ) -> None:
        return None

    async def list_recent_messages(
        self,
        session_id: str,
        *,
        limit: int,
    ) -> list[ChatMessage]:
        return []

    async def append_messages(
        self,
        messages: Sequence[ChatMessage],
    ) -> None:
        return None

    async def delete_session(
        self,
        session_id: str,
    ) -> bool:
        return True


def test_fake_chat_history_repository_satisfies_protocol() -> None:
    repository = FakeChatHistoryRepository()

    assert isinstance(repository, ChatHistoryRepository)


def test_object_missing_history_methods_does_not_satisfy_protocol() -> None:
    class InvalidChatHistoryRepository:
        async def get_session(
            self,
            session_id: str,
        ) -> ChatSession | None:
            return None

    repository = InvalidChatHistoryRepository()

    assert not isinstance(repository, ChatHistoryRepository)