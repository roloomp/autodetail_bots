from decimal import Decimal
from html import escape

from autodetail_bots.application.product_card import ProductCard
from autodetail_bots.domain.compatibility import Compatibility

NBSP = "\u00a0"
MESSAGE_LIMIT = 4096  # предел длины сообщения Telegram

COMPATIBILITY_TEXT = {
    Compatibility.YES: "Есть ✅",
    Compatibility.NO: "Нет ❌",
    Compatibility.UNKNOWN: "Неизвестно ❔",
}


def format_price(price: Decimal | None) -> str:
    if price is None:
        return "уточняйте"
    if price == price.to_integral_value():
        number = f"{int(price):,}".replace(",", NBSP)
    else:
        number = f"{price:,.2f}".replace(",", NBSP).replace(".", ",")
    return f"{number}{NBSP}₽"


def format_quantity(quantity: int) -> str:
    return f"{quantity} шт." if quantity > 0 else "нет в наличии"


def cut(text: str, limit: int) -> str:
    """Обрезает до экранирования, чтобы не разорвать HTML-сущность."""
    return escape(text if len(text) <= limit else text[: limit - 1].rstrip() + "…")


def format_card(card: ProductCard) -> str:
    """Текст карточки товара для Telegram (parse_mode=HTML). Пустые поля не выводятся."""
    product = card.product
    price = format_price(product.price)
    if product.price_is_from:
        price = f"от {price}"
    lines = [f"<b>{cut(product.name, 300)}</b>"]
    if product.article:
        lines.append(f"Артикул: <code>{cut(product.article, 100)}</code>")
    if product.manufacturer:
        lines.append(f"Производитель: {cut(product.manufacturer, 150)}")
    lines.append(f"Цена: <b>{price}</b>")

    lines.append("")
    if card.vehicle_label:
        lines.append(f"🚗 {escape(card.vehicle_label)}")
    else:
        lines.append("🚗 Автомобиль не выбран")
    lines.append(f"Совместимость: {COMPATIBILITY_TEXT[card.compatibility]}")

    lines += ["", "<b>Наличие в магазинах</b>"]
    if not card.stock:
        lines.append("Сведения о наличии пока не добавлены.")
    elif not any(stock.quantity > 0 for stock in card.stock):
        lines.append("Сейчас нет в наличии ни в одном магазине.")
    # сначала магазины, где товар есть; порядок внутри групп сохраняется
    stores = sorted(card.stock, key=lambda stock: stock.quantity <= 0)
    for index, stock in enumerate(stores):
        icon = "🟢" if stock.quantity > 0 else "⚪"
        block = f"{icon} {cut(stock.store_name, 100)} — {format_quantity(stock.quantity)}"
        place = ", ".join(part for part in (stock.city, stock.address) if part)
        if place:
            block += f"\n<i>{cut(place, 200)}</i>"
        # запас на строку «…и ещё N»
        if len("\n".join([*lines, block])) > MESSAGE_LIMIT - 50:
            lines.append(f"…и ещё магазинов: {len(stores) - index}")
            break
        lines.append(block)
    return "\n".join(lines)
