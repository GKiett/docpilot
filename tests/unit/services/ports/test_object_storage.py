from src.services.ports.object_storage import ObjectStorage


class FakeObjectStorage:
    async def put_bytes(
        self,
        key: str,
        data: bytes,
        *,
        content_type: str | None = None,
    ) -> None:
        return None

    async def get_bytes(
        self,
        key: str,
    ) -> bytes:
        return b""

    async def exists(
        self,
        key: str,
    ) -> bool:
        return False

    async def delete(
        self,
        key: str,
    ) -> None:
        return None


def test_fake_object_storage_satisfies_protocol() -> None:
    storage = FakeObjectStorage()

    assert isinstance(storage, ObjectStorage)


def test_object_missing_storage_method_does_not_satisfy_protocol() -> None:
    class InvalidObjectStorage:
        async def get_bytes(
            self,
            key: str,
        ) -> bytes:
            return b""

    storage = InvalidObjectStorage()

    assert not isinstance(storage, ObjectStorage)