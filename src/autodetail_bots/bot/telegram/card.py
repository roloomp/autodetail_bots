from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.application.product_card import build_product_card
from autodetail_bots.bot.card_text import format_card
from autodetail_bots.bot.telegram.keyboards import card_keyboard
from autodetail_bots.domain.entities import Vehicle
from autodetail_bots.infrastructure.db.repositories import CatalogRepository, UserRepository


async def render_card(
    session: AsyncSession,
    state: FSMContext,
    user_id: int,
    product_id: int,
) -> tuple[str, InlineKeyboardMarkup] | None:
    """Текст и кнопки карточки с учётом автомобиля, сохранённого у пользователя."""
    saved = await UserRepository(session).get_vehicle(user_id)
    vehicle = Vehicle(saved.model_id, saved.year) if saved else None

    card = await build_product_card(CatalogRepository(session), product_id, vehicle)
    if card is None:
        return None

    await state.update_data(product_id=product_id)
    label = saved.label if saved else None
    return format_card(card, label), card_keyboard(has_vehicle=saved is not None)