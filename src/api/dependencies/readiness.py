from collections.abc import Awaitable, Callable
from typing import cast

from fastapi import FastAPI, Request

ReadinessCheck = Callable[[], Awaitable[bool]]
ReadinessChecks = dict[str, ReadinessCheck]


def register_readiness_check(
    app: FastAPI,
    name: str,
    check: ReadinessCheck,
) -> None:
    checks = cast(
        ReadinessChecks,
        getattr(app.state, "readiness_checks", {}),
    )

    checks[name] = check
    app.state.readiness_checks = checks


async def dependencies_are_ready(request: Request) -> bool:
    checks = cast(
        ReadinessChecks,
        getattr(request.app.state, "readiness_checks", {}),
    )

    for check in checks.values():
        try:
            if not await check():
                return False
        except Exception:
            return False

    return True