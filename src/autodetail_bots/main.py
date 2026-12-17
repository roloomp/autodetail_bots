import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from autodetail_bots.bot.telegram.catalog import router as catalog_router
from autodetail_bots.bot.telegram.errors import router as errors_router
from autodetail_bots.bot.telegram.middlewares import DbSessionMiddleware
from autodetail_bots.bot.telegram.search import router as search_router
from autodetail_bots.bot.telegram.stale import router as stale_router
from autodetail_bots.bot.telegram.vehicle import router as vehicle_router
from autodetail_bots.config import Settings
from autodetail_bots.infrastructure.db.session import create_engine, create_session_factory


def build_dispatcher(session_factory: async_sessionmaker[AsyncSession]) -> Dispatcher:
    """Роутеры модульные, поэтому диспетчер собирается один раз за процесс."""
    dp = Dispatcher()
    dp.update.outer_middleware(DbSessionMiddleware(session_factory))
    dp.include_router(errors_router)
    dp.include_router(vehicle_router)  # раньше поиска, иначе год уйдёт в поиск запчастей
    dp.include_router(catalog_router)
    dp.include_router(search_router)
    dp.include_router(stale_router)  # последним: ловит всё остальное
    return dp


async def run() -> None:
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = build_dispatcher(session_factory)

    try:
        await dp.start_polling(bot)
    finally:
        await engine.dispose()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    asyncio.run(run())
