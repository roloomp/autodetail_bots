from html import escape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.bot.telegram.card import open_card
from autodetail_bots.bot.telegram.keyboards import (
    BACK_TO_START,
    CATALOG,
    CategoryCallback,
    CategoryProductCallback,
    options_keyboard,
    products_keyboard,
)
from autodetail_bots.infrastructure.db.repositories import CatalogRepository

router = Router()

ROOT_TEXT = "Каталог. Выбери категорию:"
EMPTY_TEXT = "В этой категории пока нет товаров."


async def _show_root(message: Message, session: AsyncSession) -> None:
    categories = await CatalogRepository(session).list_categories()
    await message.edit_text(
        ROOT_TEXT,
        reply_markup=options_keyboard(categories, lambda i: CategoryCallback(id=i), "← В начало", BACK_TO_START),
    )


async def _show_category(message: Message, session: AsyncSession, category_id: int) -> None:
    """Подкатегории, а если их нет, то товары категории. «Назад» ведёт на уровень выше."""
    repo = CatalogRepository(session)
    category = await repo.get_category(category_id)
    if category is None:
        await _show_root(message, session)
        return

    if category.parent_id is None:
        back_text, back_data = "← К каталогу", CATALOG
    else:
        back_text, back_data = "← Назад", CategoryCallback(id=category.parent_id).pack()
    title = f"<b>{escape(category.name)}</b>"

    children = await repo.list_categories(category_id)
    if children:
        await message.edit_text(
            f"{title}\nВыбери подкатегорию:",
            reply_markup=options_keyboard(children, lambda i: CategoryCallback(id=i), back_text, back_data),
        )
        return

    products = await repo.list_products(category_id)
    if not products:
        await message.edit_text(
            f"{title}\n{EMPTY_TEXT}",
            reply_markup=options_keyboard([], lambda i: CategoryCallback(id=i), back_text, back_data),
        )
        return
    await message.edit_text(
        f"{title}\nВыбери товар:",
        reply_markup=products_keyboard(products, back_text, back_data, category_id=category_id),
    )


@router.callback_query(F.data == CATALOG)
async def open_catalog(callback: CallbackQuery, session: AsyncSession) -> None:
    await callback.answer()
    if isinstance(callback.message, Message):
        await _show_root(callback.message, session)


@router.callback_query(CategoryCallback.filter())
async def open_category(callback: CallbackQuery, callback_data: CategoryCallback, session: AsyncSession) -> None:
    await callback.answer()
    if isinstance(callback.message, Message):
        await _show_category(callback.message, session, callback_data.id)


@router.callback_query(CategoryProductCallback.filter())
async def open_category_product(
    callback: CallbackQuery,
    callback_data: CategoryProductCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    back = ("← К категории", CategoryCallback(id=callback_data.category_id).pack())
    rendered = await open_card(session, state, callback.from_user.id, callback_data.id, back)
    if rendered is None:
        await callback.answer("Товар не найден", show_alert=True)
        return
    await callback.answer()
    text, markup = rendered
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=markup)
