import asyncio

from src.config.settings import get_settings
from src.infrastructure.readiness import (
    check_chroma,
    check_postgres,
    check_redis,
)


async def main() -> int:
    settings = get_settings()

    postgres_dsn = (
        settings.database.dsn.get_secret_value()
        if settings.database.dsn is not None
        else None
    )

    redis_url = (
        settings.redis.url.get_secret_value()
        if settings.redis.url is not None
        else None
    )

    postgres_ready = await check_postgres(postgres_dsn)
    redis_ready = await check_redis(redis_url)
    chroma_ready = await check_chroma(
        settings.chroma.host,
        settings.chroma.port,
    )

    results = {
        "postgres": postgres_ready,
        "redis": redis_ready,
        "chromadb": chroma_ready,
    }

    for dependency, is_ready in results.items():
        print(f"{dependency}={is_ready}")

    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))