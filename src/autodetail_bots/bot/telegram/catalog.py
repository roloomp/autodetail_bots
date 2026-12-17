from html import escape

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.application.product_list import category_page
from autodetail_bots.bot.list_text import format_list
from autodetail_bots.bot.telegram.common import LeaveFormMiddleware, answer, edit, has_message
from autodetail_bots.bot.telegram.keyboards import (
    BACK_TO_START,
    CATALOG,
    CATEGORY,
    CategoryCallback,
    CategoryPageCallback,
    options_keyboard,
    products_keyboard,
)
from autodetail_bots.infrastructure.db.repositories import CatalogRepository, UserRepository

router = Router()
router.callback_query.filter(has_message)
router.callback_query.middleware(LeaveFormMiddleware())

ROOT_TEXT = "Каталог. Выбери категорию:"
EMPTY_TEXT = "В этой категории пока нет товаров."
NO_CATEGORY_TEXT = "Этой категории больше нет."
NO_PAGE_TEXT = "Такой страницы больше нет, показываю ближайшую."


async def _show_root(message: Message, session: AsyncSession) -> None:
    categories = await CatalogRepository(session).list_categories()
    markup = options_keyboard(categories, lambda i: CategoryCallback(id=i), "← В начало", BACK_TO_START)
    await edit(message, ROOT_TEXT, markup)


async def _show_category(
    callback: CallbackQuery,
    message: Message,
    session: AsyncSession,
    category_id: int,
    number: int = 1,
) -> None:
    """Подкатегории, а если их нет, то страница товаров. «Назад» ведёт на уровень выше."""
    repo = CatalogRepository(session)
    category = await repo.get_category(category_id)
    if category is None:
        await answer(callback, NO_CATEGORY_TEXT, alert=True)
        await _show_root(message, session)
        return

    if category.parent_id is None:
        back_text, back_data = "← К каталогу", CATALOG
    else:
        back_text, back_data = "← К разделу", CategoryCallback(id=category.parent_id).pack()
    title = f"<b>{escape(category.name)}</b>"

    children = await repo.list_categories(category_id)
    if children:
        await answer(callback)
        markup = options_keyboard(children, lambda i: CategoryCallback(id=i), back_text, back_data)
        await edit(message, f"{title}\nВыбери подкатегорию:", markup)
        return

    page = await category_page(repo, UserRepository(session), callback.from_user.id, category_id, number)
    if page is None:
        await answer(callback)
        markup = options_keyboard([], lambda i: CategoryCallback(id=i), back_text, back_data)
        await edit(message, f"{title}\n{EMPTY_TEXT}", markup)
        return
    await answer(callback, NO_PAGE_TEXT if page.number != number else None)
    markup = products_keyboard(page, CATEGORY, str(category_id), back_text, back_data)
    await edit(message, format_list(f"{title}\nВыбери товар:", page), markup)


@router.callback_query(F.data == CATALOG)
async def open_catalog(callback: CallbackQuery, session: AsyncSession) -> None:
    await answer(callback)
    if isinstance(callback.message, Message):
        await _show_root(callback.message, session)


@router.callback_query(CategoryCallback.filter())
async def open_category(callback: CallbackQuery, callback_data: CategoryCallback, session: AsyncSession) -> None:
    if isinstance(callback.message, Message):
        await _show_category(callback, callback.message, session, callback_data.id)


@router.callback_query(CategoryPageCallback.filter())
async def open_category_page(
    callback: CallbackQuery,
    callback_data: CategoryPageCallback,
    session: AsyncSession,
) -> None:
    """Листание категории и возврат в неё из карточки."""
    if isinstance(callback.message, Message):
        await _show_category(callback, callback.message, session, callback_data.category_id, callback_data.page)
