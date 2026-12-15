from aiogram.types import InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.bot.home_text import format_home
from autodetail_bots.bot.telegram.keyboards import home_keyboard
from autodetail_bots.infrastructure.db.repositories import UserRepository


async def render_home(session: AsyncSession, user_id: int) -> tuple[str, InlineKeyboardMarkup]:
    """Стартовый экран: приветствие, выбранный автомобиль (если есть) и кнопка его выбора или смены."""
    saved = await UserRepository(session).get_vehicle(user_id)
    label = saved.label if saved else None
    return format_home(label), home_keyboard(has_vehicle=saved is not None)
