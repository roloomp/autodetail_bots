from decimal import Decimal

from autodetail_bots.bot.telegram.keyboards import CAR_PICK, MAX_TITLE_LENGTH, home_keyboard, products_keyboard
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


def test_home_keyboard_offers_to_pick_vehicle():
    button = home_keyboard(has_vehicle=False).inline_keyboard[0][0]
    assert button.text == "🚗 Подобрать по автомобилю"
    assert button.callback_data == CAR_PICK


def test_home_keyboard_offers_to_change_vehicle():
    button = home_keyboard(has_vehicle=True).inline_keyboard[0][0]
    assert button.text == "🚗 Сменить автомобиль"
    assert button.callback_data == CAR_PICK
