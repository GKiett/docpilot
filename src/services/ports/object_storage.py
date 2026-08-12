from typing import Protocol, runtime_checkable


@runtime_checkable
class ObjectStorage(Protocol):
    async def put_bytes(
        self,
        key: str,
        data: bytes,
        *,
        content_type: str | None = None,
    ) -> None:
        ...

    async def get_bytes(
        self,
        key: str,
    ) -> bytes:
        ...

    async def exists(
        self,
        key: str,
    ) -> bool:
        ...

    async def delete(
        self,
        key: str,
    ) -> None:
        ...