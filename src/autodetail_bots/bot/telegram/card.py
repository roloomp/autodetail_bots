from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.application.product_card import open_product_card
from autodetail_bots.bot.card_text import format_card
from autodetail_bots.bot.telegram.keyboards import BACK_TO_RESULTS, card_keyboard
from autodetail_bots.infrastructure.db.repositories import CatalogRepository, UserRepository

# Кнопка «назад» на карточке: (текст, callback_data). По умолчанию возвращает к результатам поиска.
SEARCH_BACK = ("← К результатам", BACK_TO_RESULTS)


async def render_card(
    session: AsyncSession,
    user_id: int,
    product_id: int,
    back: tuple[str, str],
) -> tuple[str, InlineKeyboardMarkup] | None:
    """Текст и кнопки карточки с учётом автомобиля пользователя. Состояние диалога не меняет."""
    card = await open_product_card(CatalogRepository(session), UserRepository(session), user_id, product_id)
    if card is None:
        return None
    markup = card_keyboard(has_vehicle=card.vehicle_label is not None, back_text=back[0], back_data=back[1])
    return format_card(card), markup


async def open_card(
    session: AsyncSession,
    state: FSMContext,
    user_id: int,
    product_id: int,
    back: tuple[str, str] = SEARCH_BACK,
) -> tuple[str, InlineKeyboardMarkup] | None:
    """Показать карточку и запомнить, какой товар открыт и куда ведёт «назад»."""
    rendered = await render_card(session, user_id, product_id, back)
    if rendered is not None:
        await state.update_data(product_id=product_id, card_back=list(back))
    return rendered


async def reopen_card(
    session: AsyncSession,
    state: FSMContext,
    user_id: int,
) -> tuple[str, InlineKeyboardMarkup] | None:
    """Снова показать последнюю открытую карточку с той же кнопкой «назад» (например, после смены автомобиля)."""
    data = await state.get_data()
    product_id = data.get("product_id")
    if not product_id:
        return None
    saved_back = data.get("card_back")
    back = (str(saved_back[0]), str(saved_back[1])) if saved_back else SEARCH_BACK
    return await open_card(session, state, user_id, product_id, back)
