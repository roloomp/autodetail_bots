from collections.abc import Callable

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from autodetail_bots.bot.card_text import format_price
from autodetail_bots.domain.entities import Option, Product

BACK_TO_RESULTS = "back_to_results"
BACK_TO_START = "back_to_start"
CAR_START = "car_start"  # выбор автомобиля из карточки товара
CAR_PICK = "car_pick"  # выбор автомобиля с главного экрана
CAR_CANCEL = "car_cancel"
CAR_BACK_MAKES = "car_back_makes"
CAR_BACK_MODELS = "car_back_models"
CAR_BACK_YEAR = "car_back_year"


MAX_TITLE_LENGTH = 40


def _short(text: str, limit: int = MAX_TITLE_LENGTH) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


class ProductCallback(CallbackData, prefix="product"):
    id: int


class MakeCallback(CallbackData, prefix="make"):
    id: int


class ModelCallback(CallbackData, prefix="model"):
    id: int


class EngineCallback(CallbackData, prefix="engine"):
    id: int  # 0 = двигатель не выбран


def products_keyboard(products: list[Product]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for product in products:
        price = format_price(product.price)
        title = _short(f"{product.name} · {product.manufacturer}")
        text = f"{title} · {price}"
        builder.button(text=text, callback_data=ProductCallback(id=product.id))
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="← В начало", callback_data=BACK_TO_START))
    return builder.as_markup()


def home_keyboard(has_vehicle: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    text = "🚗 Сменить автомобиль" if has_vehicle else "🚗 Подобрать по автомобилю"
    builder.button(text=text, callback_data=CAR_PICK)
    return builder.as_markup()


def card_keyboard(has_vehicle: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    text = "🚗 Сменить автомобиль" if has_vehicle else "🚗 Проверить совместимость"
    builder.button(text=text, callback_data=CAR_START)
    builder.button(text="← К результатам", callback_data=BACK_TO_RESULTS)
    builder.adjust(1)
    return builder.as_markup()


def options_keyboard(
    options: list[Option],
    make_callback: Callable[[int], CallbackData],
    back_text: str,
    back_data: str,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for option in options:
        builder.button(text=option.name, callback_data=make_callback(option.id))
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text=back_text, callback_data=back_data))
    return builder.as_markup()


def year_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="← К моделям", callback_data=CAR_BACK_MODELS)
    return builder.as_markup()


def engines_keyboard(engines: list[Option]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for engine in engines:
        builder.button(text=engine.name, callback_data=EngineCallback(id=engine.id))
    builder.button(text="Не знаю / пропустить", callback_data=EngineCallback(id=0))
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="← К году", callback_data=CAR_BACK_YEAR))
    return builder.as_markup()
