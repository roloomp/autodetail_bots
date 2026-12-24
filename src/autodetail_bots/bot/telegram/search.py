import secrets
from html import escape

from aiogram import F, Router
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.application.product_list import search_page
from autodetail_bots.bot.help_text import format_help
from autodetail_bots.bot.list_text import format_list
from autodetail_bots.bot.telegram.card import render_card
from autodetail_bots.bot.telegram.common import LeaveFormMiddleware, answer, edit, has_message
from autodetail_bots.bot.telegram.home import render_home
from autodetail_bots.bot.telegram.keyboards import (
    BACK_TO_START,
    HELP,
    SEARCH,
    SEARCH_START,
    ProductCallback,
    SearchPageCallback,
    not_found_keyboard,
    products_keyboard,
    to_start_keyboard,
)
from autodetail_bots.infrastructure.db.repositories import CatalogRepository, UserRepository

router = Router()
router.callback_query.filter(has_message)
router.callback_query.middleware(LeaveFormMiddleware())

SEARCH_PROMPT = "Напиши название запчасти или артикул."
NOT_FOUND_TEXT = "Ничего не нашлось. Проверь написание, попробуй часть названия или артикула, или открой каталог."
RESULTS_EXPIRED_TEXT = "Результаты устарели. Напиши название или артикул, и я поищу заново."
NO_PRODUCT_TEXT = "Товар не найден"
NO_PAGE_TEXT = "Такой страницы больше нет, показываю ближайшую."

MAX_SAVED_SEARCHES = 20  # столько прошлых списков результатов ещё можно листать
MAX_QUERY_IN_TITLE = 100


async def _remember_query(state: FSMContext, query: str) -> str:
    """Запомнить запрос и вернуть его ключ для кнопок. У каждого списка результатов ключ свой."""
    searches: dict[str, str] = dict((await state.get_data()).get("searches", {}))
    ref = secrets.token_hex(4)
    searches[ref] = query
    await state.update_data(searches=dict(list(searches.items())[-MAX_SAVED_SEARCHES:]))
    return ref


async def _results(
    session: AsyncSession,
    user_id: int,
    query: str,
    ref: str,
    number: int,
) -> tuple[str, InlineKeyboardMarkup, int] | None:
    page = await search_page(CatalogRepository(session), UserRepository(session), user_id, query, number)
    if page is None:
        return None
    short = query if len(query) <= MAX_QUERY_IN_TITLE else query[:MAX_QUERY_IN_TITLE] + "…"
    title = f"Нашлось по запросу «{escape(short)}»:"
    return format_list(title, page), products_keyboard(page, SEARCH, ref), page.number


@router.message(CommandStart())
async def start(message: Message, session: AsyncSession, state: FSMContext) -> None:
    await state.set_state(None)
    user_id = message.from_user.id if message.from_user else message.chat.id  # в личном чате это одно и то же
    text, markup = await render_home(session, user_id)
    await message.answer(text, reply_markup=markup)


@router.message(StateFilter(None), F.text, ~F.text.startswith("/"))
async def quick_search(message: Message, session: AsyncSession, state: FSMContext) -> None:
    query = (message.text or "").strip()
    user_id = message.from_user.id if message.from_user else message.chat.id
    ref = await _remember_query(state, query) if query else ""
    results = await _results(session, user_id, query, ref, 1) if query else None
    if results is None:
        await message.answer(NOT_FOUND_TEXT, reply_markup=not_found_keyboard())
        return
    text, markup, _ = results
    await message.answer(text, reply_markup=markup)


@router.callback_query(F.data == SEARCH_START)
async def start_search(callback: CallbackQuery) -> None:
    await answer(callback)
    if isinstance(callback.message, Message):
        await edit(callback.message, SEARCH_PROMPT, to_start_keyboard("✖️ Отмена"))


@router.callback_query(SearchPageCallback.filter())
async def show_results_page(
    callback: CallbackQuery,
    callback_data: SearchPageCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    """Листание результатов и возврат к ним из карточки."""
    query = (await state.get_data()).get("searches", {}).get(callback_data.ref)
    results = None
    if query:
        results = await _results(session, callback.from_user.id, query, callback_data.ref, callback_data.page)
    if results is None:
        await answer(callback)
        if isinstance(callback.message, Message):
            await edit(callback.message, RESULTS_EXPIRED_TEXT, to_start_keyboard())
        return
    text, markup, number = results
    await answer(callback, NO_PAGE_TEXT if number != callback_data.page else None)
    if isinstance(callback.message, Message):
        await edit(callback.message, text, markup)


@router.callback_query(ProductCallback.filter())
async def show_product(callback: CallbackQuery, callback_data: ProductCallback, session: AsyncSession) -> None:
    rendered = await render_card(session, callback.from_user.id, callback_data)
    if rendered is None:
        await answer(callback, NO_PRODUCT_TEXT, alert=True)
        return
    await answer(callback)
    if isinstance(callback.message, Message):
        await edit(callback.message, *rendered)


@router.callback_query(F.data == BACK_TO_START)
async def back_to_start(callback: CallbackQuery, session: AsyncSession) -> None:
    await answer(callback)
    if isinstance(callback.message, Message):
        await edit(callback.message, *await render_home(session, callback.from_user.id))


@router.callback_query(F.data == HELP)
async def show_help(callback: CallbackQuery, session: AsyncSession) -> None:
    await answer(callback)
    if isinstance(callback.message, Message):
        contacts = await CatalogRepository(session).list_store_contacts()
        await edit(callback.message, format_help(contacts), to_start_keyboard())
