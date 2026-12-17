from autodetail_bots.application.product_list import ProductPage
from autodetail_bots.domain.compatibility import Compatibility

STATUS_ICONS = {
    Compatibility.YES: "✅",
    Compatibility.NO: "❌",
    Compatibility.UNKNOWN: "❔",
}
LEGEND = "✅ Совместим · ❌ Не совместим · ❔ Неизвестно"


def format_list(title: str, page: ProductPage) -> str:
    """Заголовок списка товаров (HTML). title должен быть уже экранирован."""
    lines = [title]
    if page.pages > 1:
        lines.append(f"Страница {page.number} из {page.pages}")
    if page.has_statuses:
        lines.append(LEGEND)
    return "\n".join(lines)
