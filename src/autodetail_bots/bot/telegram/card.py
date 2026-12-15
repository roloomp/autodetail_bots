from aiogram.types import InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.application.product_card import open_product_card
from autodetail_bots.bot.card_text import format_card
from autodetail_bots.bot.telegram.keyboards import card_keyboard
from autodetail_bots.infrastructure.db.repositories import CatalogRepository, UserRepository


async def render_card(
    session: AsyncSession,
    user_id: int,
    product_id: int,
) -> tuple[str, InlineKeyboardMarkup] | None:
    """Текст и кнопки карточки с учётом автомобиля пользователя. Состояние диалога не меняет."""
    card = await open_product_card(CatalogRepository(session), UserRepository(session), user_id, product_id)
    if card is None:
        return None
    return format_card(card), card_keyboard(has_vehicle=card.vehicle_label is not None)
