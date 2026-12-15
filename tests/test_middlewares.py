import asyncio

import pytest

from autodetail_bots.bot.telegram.middlewares import DbSessionMiddleware


class FakeSession:
    def __init__(self) -> None:
        self.commits = 0
        self.closed = False

    async def commit(self) -> None:
        self.commits += 1

    async def __aenter__(self) -> FakeSession:
        return self

    async def __aexit__(self, *exc_info) -> None:
        self.closed = True


def make_middleware() -> tuple[DbSessionMiddleware, FakeSession]:
    session = FakeSession()
    return DbSessionMiddleware(lambda: session), session  # type: ignore[arg-type]


def test_commit_after_successful_handler():
    middleware, session = make_middleware()
    seen = {}

    async def handler(event, data):
        seen["session"] = data["session"]
        return "ok"

    result = asyncio.run(middleware(handler, object(), {}))  # type: ignore[arg-type]
    assert result == "ok"
    assert seen["session"] is session
    assert session.commits == 1
    assert session.closed


def test_no_commit_when_handler_fails():
    middleware, session = make_middleware()

    async def handler(event, data):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        asyncio.run(middleware(handler, object(), {}))  # type: ignore[arg-type]
    assert session.commits == 0
    assert session.closed
