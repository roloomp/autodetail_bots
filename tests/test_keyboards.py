from decimal import Decimal

from aiogram.types import InlineKeyboardMarkup

from autodetail_bots.bot.telegram.keyboards import (
    BACK_TO_RESULTS,
    BACK_TO_START,
    CAR_PICK,
    CATALOG,
    MAX_TITLE_LENGTH,
    CategoryCallback,
    CategoryProductCallback,
    ProductCallback,
    card_keyboard,
    home_keyboard,
    products_keyboard,
)
from autodetail_bots.domain.entities import Product


def make_product(name: str, manufacturer: str = "Toyota") -> Product:
    return Product(1, "OF-1", name, manufacturer, Decimal("9800"), 10)


def button_texts(products: list[Product]) -> list[str]:
    keyboard = products_keyboard(products)
    return [button.text for row in keyboard.inline_keyboard for button in row]


def test_short_title_is_kept():
    text = button_texts([make_product("Масляный фильтр")])[0]
    assert text == "Масляный фильтр · Toyota · 9\u00a0800\u00a0₽"


def test_long_title_is_shortened_but_price_stays():
    long_name = "Комплект тормозных колодок передних усиленных для тяжёлых условий эксплуатации"
    text = button_texts([make_product(long_name, "Очень длинное название производителя")])[0]
    assert "…" in text
    assert text.endswith("9\u00a0800\u00a0₽")
    assert len(text) <= MAX_TITLE_LENGTH + len(" · 9 800 ₽")


def test_back_to_start_button_is_last():
    assert button_texts([make_product("Фильтр")])[-1] == "← В начало"


def callbacks(markup: InlineKeyboardMarkup) -> dict[str, str]:
    return {button.callback_data or "": button.text for row in markup.inline_keyboard for button in row}


def test_home_keyboard_offers_to_pick_vehicle():
    assert callbacks(home_keyboard(has_vehicle=False))[CAR_PICK] == "🚗 Подобрать по автомобилю"


def test_home_keyboard_offers_to_change_vehicle():
    assert callbacks(home_keyboard(has_vehicle=True))[CAR_PICK] == "🚗 Сменить автомобиль"


def test_home_keyboard_has_catalog_button():
    assert callbacks(home_keyboard(has_vehicle=False))[CATALOG] == "📂 Каталог"


def test_products_keyboard_default_back_goes_to_start():
    markup = products_keyboard([make_product("Фильтр")])
    assert callbacks(markup)[BACK_TO_START] == "← В начало"
    assert markup.inline_keyboard[0][0].callback_data == ProductCallback(id=1).pack()


def test_products_from_category_use_category_callback_and_custom_back():
    back_data = CategoryCallback(id=5).pack()
    markup = products_keyboard([make_product("Фильтр")], "← Назад", back_data, category_id=7)
    assert markup.inline_keyboard[0][0].callback_data == CategoryProductCallback(id=1, category_id=7).pack()
    assert callbacks(markup)[back_data] == "← Назад"


def test_card_keyboard_back_button_is_configurable():
    markup = card_keyboard(has_vehicle=False, back_text="← К категории", back_data="cat:5")
    assert callbacks(markup)["cat:5"] == "← К категории"
    assert BACK_TO_RESULTS not in callbacks(markup)


def test_callback_data_fits_telegram_limit():
    longest = CategoryProductCallback(id=999_999_999, category_id=999_999_999).pack()
    assert len(longest.encode()) <= 64
