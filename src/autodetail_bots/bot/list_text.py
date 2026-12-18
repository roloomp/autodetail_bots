from html import escape

from autodetail_bots.application.product_list import ProductPage
from autodetail_bots.domain.compatibility import Compatibility

STATUS_ICONS = {
    Compatibility.YES: "✅",
    Compatibility.NO: "❌",
    Compatibility.UNKNOWN: "❔",
}
LEGEND = "✅ Совместим · ❌ Не совместим · ❔ Неизвестно"


def format_list(title: str, page: ProductPage) -> str:
    """Заголовок страницы товаров (HTML). Сами товары идут кнопками под ним.

    title должен быть уже экранирован.
    """
    lines = [title]
    summary = f"Всего: {page.total}"
    if page.pages > 1:
        summary += f" · страница {page.number} из {page.pages}"
    lines.append(summary)
    if page.vehicle_label:
        lines.append(f"🚗 {escape(page.vehicle_label)}")
    if page.has_statuses:
        lines.append(LEGEND)
    return "\n".join(lines)
