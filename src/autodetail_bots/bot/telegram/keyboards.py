from collections.abc import Callable
from typing import Final, Literal

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from pydantic import Field

from autodetail_bots.application.product_list import ProductPage
from autodetail_bots.bot.card_text import format_price
from autodetail_bots.bot.list_text import STATUS_ICONS
from autodetail_bots.domain.entities import Option

BACK_TO_START = "back_to_start"
CATALOG = "catalog"  # корень каталога
SEARCH_START = "search_start"
HELP = "help"
NOOP = "noop"  # номер страницы: кнопка ничего не делает
CAR_PICK = "car_pick"  # выбор автомобиля с главного экрана
CAR_CLEAR = "car_clear"  # убрать автомобиль с главного экрана
CAR_CANCEL = "car_cancel"
CAR_BACK_MAKES = "car_back_makes"
CAR_BACK_MODELS = "car_back_models"
CAR_BACK_YEAR = "car_back_year"


BUTTON_WIDTH = 42  # столько символов помещается в кнопку на телефоне без обрезки


def _short(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


MAX_ID = 2**31 - 1  # больше не помещается в integer PostgreSQL
SEARCH: Final = "s"  # карточка открыта из результатов поиска
CATEGORY: Final = "c"  # карточка открыта из категории


class CategoryCallback(CallbackData, prefix="cat"):
    id: int = Field(ge=0, le=MAX_ID)


class CategoryPageCallback(CallbackData, prefix="cp"):
    category_id: int = Field(ge=0, le=MAX_ID)
    page: int = Field(ge=0, le=MAX_ID)


class SearchPageCallback(CallbackData, prefix="sp"):
    ref: str  # ключ запроса в FSM: сам запрос в 64 байта кнопки не помещается
    page: int = Field(ge=0, le=MAX_ID)


class ProductCallback(CallbackData, prefix="p"):
    """Открыть товар. Кнопка сама помнит, откуда открыта карточка, поэтому «назад» верен и в старых сообщениях."""

    id: int = Field(ge=0, le=MAX_ID)
    src: Literal["s", "c"]
    ref: str  # для поиска ключ запроса, для каталога id категории
    page: int = Field(ge=0, le=MAX_ID)


class CarCallback(CallbackData, prefix="car"):
    """Выбор автомобиля из карточки: те же поля, чтобы вернуться именно в эту карточку."""

    id: int = Field(ge=0, le=MAX_ID)
    src: Literal["s", "c"]
    ref: str
    page: int = Field(ge=0, le=MAX_ID)


class CarClearCallback(CallbackData, prefix="ccl"):
    """Убрать автомобиль, не выходя из карточки: поля те же, чтобы остаться в ней."""

    id: int = Field(ge=0, le=MAX_ID)
    src: Literal["s", "c"]
    ref: str
    page: int = Field(ge=0, le=MAX_ID)


class MakeCallback(CallbackData, prefix="make"):
    id: int = Field(ge=0, le=MAX_ID)


class ModelCallback(CallbackData, prefix="model"):
    id: int = Field(ge=0, le=MAX_ID)


class EngineCallback(CallbackData, prefix="engine"):
    id: int = Field(ge=0, le=MAX_ID)  # 0 = двигатель не выбран


def back_button(origin: ProductCallback) -> tuple[str, str]:
    """Кнопка «назад» на карточке: (текст, callback_data)."""
    if origin.src == CATEGORY and origin.ref.isascii() and origin.ref.isdecimal():
        return "← К категории", CategoryPageCallback(category_id=int(origin.ref), page=origin.page).pack()
    return "← К результатам", SearchPageCallback(ref=origin.ref, page=origin.page).pack()


def products_keyboard(
    page: ProductPage,
    src: Literal["s", "c"],
    ref: str,
    back_text: str = "← В начало",
    back_data: str = BACK_TO_START,
) -> InlineKeyboardMarkup:
    """Каждый товар отдельной кнопкой: под ними листание и «назад».

    Название сокращается так, чтобы цена в конце кнопки не обрезалась.
    """
    builder = InlineKeyboardBuilder()
    for item in page.items:
        product = item.product
        price = format_price(product.price)
        if product.price_is_from:
            price = f"от {price}"
        icon = f"{STATUS_ICONS[item.compatibility]} " if item.compatibility else ""
        title = " · ".join(part for part in (product.name, product.manufacturer) if part)
        room = max(BUTTON_WIDTH - len(icon) - len(price) - 3, 10)
        builder.button(
            text=f"{icon}{_short(title, room)} · {price}",
            callback_data=ProductCallback(id=product.id, src=src, ref=ref, page=page.number),
        )
    builder.adjust(1)

    if page.pages > 1:

        def to_page(number: int) -> str:
            if src == CATEGORY:
                return CategoryPageCallback(category_id=int(ref), page=number).pack()
            return SearchPageCallback(ref=ref, page=number).pack()

        row = []
        if page.number > 1:
            row.append(InlineKeyboardButton(text="‹ Назад", callback_data=to_page(page.number - 1)))
        row.append(InlineKeyboardButton(text=f"{page.number}/{page.pages}", callback_data=NOOP))
        if page.number < page.pages:
            row.append(InlineKeyboardButton(text="Далее ›", callback_data=to_page(page.number + 1)))
        builder.row(*row)

    builder.row(InlineKeyboardButton(text=back_text, callback_data=back_data))
    return builder.as_markup()


def home_keyboard(has_vehicle: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🔍 Поиск", callback_data=SEARCH_START)
    builder.button(text="📂 Каталог", callback_data=CATALOG)
    if has_vehicle:
        builder.button(text="🚗 Сменить авто", callback_data=CAR_PICK)
        builder.button(text="✖️ Убрать авто", callback_data=CAR_CLEAR)
        builder.button(text="❓ Помощь", callback_data=HELP)
        builder.adjust(2, 2, 1)
    else:
        builder.button(text="🚗 Подобрать по автомобилю", callback_data=CAR_PICK)
        builder.button(text="❓ Помощь", callback_data=HELP)
        builder.adjust(2, 1, 1)
    return builder.as_markup()


def to_start_keyboard(text: str = "← В начало") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=BACK_TO_START)]])


def not_found_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📂 Каталог", callback_data=CATALOG)
    builder.button(text="← В начало", callback_data=BACK_TO_START)
    builder.adjust(1)
    return builder.as_markup()


def card_keyboard(has_vehicle: bool, origin: ProductCallback) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if has_vehicle:
        builder.button(text="🚗 Сменить авто", callback_data=CarCallback(**origin.model_dump()))
        builder.button(text="✖️ Убрать авто", callback_data=CarClearCallback(**origin.model_dump()))
    else:
        builder.button(text="🚗 Проверить совместимость", callback_data=CarCallback(**origin.model_dump()))
    back_text, back_data = back_button(origin)
    builder.button(text=back_text, callback_data=back_data)
    builder.button(text="🏠 Меню", callback_data=BACK_TO_START)
    builder.adjust(*(2, 2) if has_vehicle else (1, 2))
    return builder.as_markup()


def options_keyboard(
    options: list[Option],
    make_callback: Callable[[int], CallbackData],
    back_text: str,
    back_data: str,
    cancel: bool = False,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for option in options:
        builder.button(text=option.name, callback_data=make_callback(option.id))
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text=back_text, callback_data=back_data))
    if cancel:
        builder.row(_cancel_button())
    return builder.as_markup()


def _cancel_button() -> InlineKeyboardButton:
    return InlineKeyboardButton(text="✖️ Отмена", callback_data=CAR_CANCEL)


def year_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="← К моделям", callback_data=CAR_BACK_MODELS)
    builder.row(_cancel_button())
    return builder.as_markup()


def engines_keyboard(engines: list[Option]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for engine in engines:
        builder.button(text=engine.name, callback_data=EngineCallback(id=engine.id))
    builder.button(text="Не знаю / пропустить", callback_data=EngineCallback(id=0))
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="← К году", callback_data=CAR_BACK_YEAR))
    builder.row(_cancel_button())
    return builder.as_markup()
