from dataclasses import replace
from decimal import Decimal

from autodetail_bots.application.product_card import ProductCard
from autodetail_bots.bot.card_text import format_card, format_price, format_quantity
from autodetail_bots.domain.compatibility import Compatibility
from autodetail_bots.domain.entities import Product, StoreStock

NBSP = "\u00a0"


def make_card(name: str = "Масляный фильтр", quantity: int = 12, vehicle_label: str | None = None) -> ProductCard:
    product = Product(1, "OF-1001", name, "Toyota", Decimal("650.00"), 10)
    stock = [StoreStock("Автодеталь — Центр", "ул. Тестовая, 1", "Якутск", quantity)]
    return ProductCard(product, Compatibility.YES, stock, vehicle_label)


def test_price_whole():
    assert format_price(Decimal("650.00")) == f"650{NBSP}₽"


def test_price_thousands():
    assert format_price(Decimal("9800")) == f"9{NBSP}800{NBSP}₽"


def test_price_with_kopecks():
    assert format_price(Decimal("1234.50")) == f"1{NBSP}234,50{NBSP}₽"


def test_card_without_price():
    card = make_card()
    card = replace(card, product=replace(card.product, price=None))
    assert "Цена: уточняйте" in format_card(card)


def test_card_skips_empty_fields():
    card = make_card()
    card = replace(
        card,
        product=replace(card.product, article="", manufacturer="", price_is_from=True),
        stock=[StoreStock("Склад", "", "", 0)],
    )
    text = format_card(card)
    assert "Артикул" not in text
    assert "Производитель" not in text
    assert f"Цена: от 650{NBSP}₽" in text
    assert "• Склад: нет в наличии" in text


def test_card_fits_telegram_limit():
    card = make_card(name="Ф" * 2000)
    text = format_card(replace(card, stock=card.stock * 500))
    assert len(text) <= 4096
    assert "…и ещё магазинов:" in text


def test_quantity_zero():
    assert format_quantity(0) == "нет в наличии"
    assert format_quantity(5) == "5 шт."


def test_card_has_main_fields():
    text = format_card(make_card())
    assert "<b>Масляный фильтр</b>" in text
    assert "<code>OF-1001</code>" in text
    assert "Совместимость: Есть ✅" in text
    assert "Якутск, ул. Тестовая, 1: 12 шт." in text


def test_card_escapes_html():
    text = format_card(make_card(name="<b>Фильтр</b> & Ко"))
    assert "&lt;b&gt;Фильтр&lt;/b&gt; &amp; Ко" in text


def test_card_shows_vehicle():
    text = format_card(make_card(vehicle_label="Toyota Camry, 2018"))
    assert "Автомобиль: Toyota Camry, 2018" in text


def test_card_without_vehicle_has_no_vehicle_line():
    assert "Автомобиль:" not in format_card(make_card())
