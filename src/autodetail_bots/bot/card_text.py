from decimal import Decimal
from html import escape

from autodetail_bots.application.product_card import ProductCard
from autodetail_bots.domain.compatibility import Compatibility

NBSP = "\u00a0"

COMPATIBILITY_TEXT = {
    Compatibility.YES: "Есть ✅",
    Compatibility.NO: "Нет ❌",
    Compatibility.UNKNOWN: "Неизвестно ❔",
}


def format_price(price: Decimal) -> str:
    if price == price.to_integral_value():
        number = f"{int(price):,}".replace(",", NBSP)
    else:
        number = f"{price:,.2f}".replace(",", NBSP).replace(".", ",")
    return f"{number}{NBSP}₽"

def format_quantity(quantity: int) -> str:
    return f"{quantity} шт." if quantity > 0 else "нет в наличии"


def format_card(card: ProductCard, vehicle_label: str | None = None) -> str:
    """Текст карточки товара для Telegram (parse_mode=HTML)."""
    product = card.product
    lines = [
        f"<b>{escape(product.name)}</b>",
        f"Артикул: <code>{escape(product.article)}</code>",
        f"Производитель: {escape(product.manufacturer)}",
        f"Цена: {format_price(product.price)}",
    ]
    if vehicle_label:
        lines.append(f"Автомобиль: {escape(vehicle_label)}")
    lines.append(f"Совместимость: {COMPATIBILITY_TEXT[card.compatibility]}")
    lines += ["", "<b>Магазины:</b>"]
    for stock in card.stock:
        place = escape(f"{stock.city}, {stock.address}")
        lines.append(f"• {escape(stock.store_name)}, {place}: {format_quantity(stock.quantity)}")
    return "\n".join(lines)