from decimal import Decimal

from aiogram.types import InlineKeyboardMarkup

from autodetail_bots.application.product_list import ListedProduct, ProductPage
from autodetail_bots.bot.telegram.keyboards import (
    BACK_TO_START,
    BUTTON_WIDTH,
    CAR_CLEAR,
    CAR_PICK,
    CATALOG,
    CarCallback,
    CarClearCallback,
    CategoryCallback,
    CategoryPageCallback,
    ProductCallback,
    card_keyboard,
    home_keyboard,
    products_keyboard,
)
from autodetail_bots.domain.entities import Product


def make_product(name: str, manufacturer: str = "Toyota") -> Product:
    return Product(1, "OF-1", name, manufacturer, Decimal("9800"), 10)


def one_page(products: list[Product]) -> ProductPage:
    return ProductPage([ListedProduct(p) for p in products], number=1, pages=1)


def button_texts(products: list[Product]) -> list[str]:
    keyboard = products_keyboard(one_page(products), "s", "abc")
    return [button.text for row in keyboard.inline_keyboard for button in row]


def test_short_title_is_kept():
    text = button_texts([make_product("Масляный фильтр")])[0]
    assert text == "Масляный фильтр · Toyota · 9\u00a0800\u00a0₽"


def test_long_title_is_shortened_but_price_stays():
    long_name = "Комплект тормозных колодок передних усиленных для тяжёлых условий эксплуатации"
    text = button_texts([make_product(long_name, "Очень длинное название производителя")])[0]
    assert "…" in text
    assert text.endswith("9\u00a0800\u00a0₽")
    assert len(text) <= BUTTON_WIDTH


def test_every_product_is_a_separate_button():
    keyboard = products_keyboard(one_page([make_product("Фильтр")] * 3), "s", "abc")
    assert [len(row) for row in keyboard.inline_keyboard] == [1, 1, 1, 1]


def test_back_to_start_button_is_last():
    assert button_texts([make_product("Фильтр")])[-1] == "← В начало"


def callbacks(markup: InlineKeyboardMarkup) -> dict[str, str]:
    return {button.callback_data or "": button.text for row in markup.inline_keyboard for button in row}


def test_home_keyboard_offers_to_pick_vehicle():
    assert callbacks(home_keyboard(has_vehicle=False))[CAR_PICK] == "🚗 Подобрать по автомобилю"


def test_home_keyboard_offers_to_change_vehicle():
    assert callbacks(home_keyboard(has_vehicle=True))[CAR_PICK] == "🚗 Сменить авто"


def test_home_keyboard_has_catalog_button():
    assert callbacks(home_keyboard(has_vehicle=False))[CATALOG] == "📂 Каталог"


def test_products_keyboard_default_back_goes_to_start():
    markup = products_keyboard(one_page([make_product("Фильтр")]), "s", "abc")
    assert callbacks(markup)[BACK_TO_START] == "← В начало"
    assert markup.inline_keyboard[0][0].callback_data == ProductCallback(id=1, src="s", ref="abc", page=1).pack()


def test_products_from_category_keep_context_and_custom_back():
    back_data = CategoryCallback(id=5).pack()
    markup = products_keyboard(one_page([make_product("Фильтр")]), "c", "7", "← Назад", back_data)
    assert markup.inline_keyboard[0][0].callback_data == ProductCallback(id=1, src="c", ref="7", page=1).pack()
    assert callbacks(markup)[back_data] == "← Назад"


def test_card_keyboard_back_returns_to_category_page():
    markup = card_keyboard(has_vehicle=False, origin=ProductCallback(id=1, src="c", ref="7", page=3))
    assert callbacks(markup)[CategoryPageCallback(category_id=7, page=3).pack()] == "← К категории"


def test_callback_data_fits_telegram_limit():
    biggest = 2**31 - 1
    for cls in (ProductCallback, CarCallback, CarClearCallback):
        longest = cls(id=biggest, src="c", ref=str(biggest), page=biggest).pack()
        assert len(longest.encode()) <= 64


def test_home_keyboard_offers_to_clear_vehicle_only_when_chosen():
    assert callbacks(home_keyboard(has_vehicle=True))[CAR_CLEAR] == "✖️ Убрать авто"
    assert CAR_CLEAR not in callbacks(home_keyboard(has_vehicle=False))


def test_card_keyboard_offers_to_clear_vehicle_only_when_chosen():
    origin = ProductCallback(id=1, src="s", ref="abc", page=1)
    with_car = callbacks(card_keyboard(has_vehicle=True, origin=origin))
    assert with_car[CarClearCallback(**origin.model_dump()).pack()] == "✖️ Убрать авто"
    without_car = callbacks(card_keyboard(has_vehicle=False, origin=origin))
    assert CarClearCallback(**origin.model_dump()).pack() not in without_car
