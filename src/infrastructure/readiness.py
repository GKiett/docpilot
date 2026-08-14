import asyncio
from contextlib import suppress

import httpx
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

DEFAULT_TIMEOUT_SECONDS = 2.0


async def check_postgres(
    dsn: str | None,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> bool:
    if dsn is None or not dsn.strip():
        return False

    engine: AsyncEngine | None = None

    try:
        engine = create_async_engine(dsn)

        async with asyncio.timeout(timeout_seconds):
            async with engine.connect() as connection:
                result = await connection.execute(text("SELECT 1"))
                return result.scalar_one() == 1

    except Exception:
        return False

    finally:
        if engine is not None:
            with suppress(Exception):
                await engine.dispose()


async def check_redis(
    url: str | None,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> bool:
    if url is None or not url.strip():
        return False

    client: Redis | None = None

    try:
        client = Redis.from_url(
            url,
            decode_responses=True,
        )

        async with asyncio.timeout(timeout_seconds):
            return bool(await client.ping())

    except Exception:
        return False

    finally:
        if client is not None:
            with suppress(Exception):
                await client.aclose()


async def check_chroma(
    host: str,
    port: int,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> bool:
    if not host.strip():
        return False

    if not 1 <= port <= 65535:
        return False

    heartbeat_url = f"http://{host}:{port}/api/v2/heartbeat"

    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.get(heartbeat_url)

        return response.is_success

    except httpx.HTTPError:
        return False