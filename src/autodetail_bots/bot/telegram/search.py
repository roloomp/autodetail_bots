from aiogram import F, Router
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.bot.telegram.card import render_card
from autodetail_bots.bot.telegram.home import render_home
from autodetail_bots.bot.telegram.keyboards import (
    BACK_TO_RESULTS,
    BACK_TO_START,
    ProductCallback,
    products_keyboard,
)
from autodetail_bots.infrastructure.db.repositories import CatalogRepository

router = Router()

RESULTS_EXPIRED_TEXT = "Результаты устарели. Напиши название или артикул, и я поищу заново."


@router.message(CommandStart())
async def start(message: Message, session: AsyncSession, state: FSMContext) -> None:
    await state.set_state(None)
    user_id = message.from_user.id if message.from_user else message.chat.id  # в личном чате это одно и то же
    text, markup = await render_home(session, user_id)
    await message.answer(text, reply_markup=markup)


@router.message(StateFilter(None), F.text, ~F.text.startswith("/"))
async def quick_search(message: Message, session: AsyncSession, state: FSMContext) -> None:
    query = (message.text or "").strip()
    products = await CatalogRepository(session).search_products(query)
    if not products:
        await message.answer("Ничего не нашлось. Попробуй другое название или артикул.")
        return
    await state.update_data(query=query)
    await message.answer("Нашлось:", reply_markup=products_keyboard(products))


@router.callback_query(ProductCallback.filter())
async def show_product(
    callback: CallbackQuery,
    callback_data: ProductCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    rendered = await render_card(session, callback.from_user.id, callback_data.id)
    if rendered is None:
        await callback.answer("Товар не найден", show_alert=True)
        return
    await state.update_data(product_id=callback_data.id)  # чтобы вернуться к товару из выбора автомобиля
    await callback.answer()
    text, markup = rendered
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=markup)


@router.callback_query(F.data == BACK_TO_RESULTS)
async def back_to_results(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    query = (await state.get_data()).get("query")
    products = await CatalogRepository(session).search_products(query) if query else []
    if not products:
        await callback.message.edit_text(RESULTS_EXPIRED_TEXT)
        return
    await callback.message.edit_text("Нашлось:", reply_markup=products_keyboard(products))


@router.callback_query(F.data == BACK_TO_START)
async def back_to_start(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await callback.answer()
    await state.update_data(query=None, product_id=None)
    if isinstance(callback.message, Message):
        text, markup = await render_home(session, callback.from_user.id)
        await callback.message.edit_text(text, reply_markup=markup)
