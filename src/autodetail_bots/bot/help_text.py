from collections.abc import Sequence
from html import escape

from autodetail_bots.domain.entities import StoreContact

HELP_TEXT = "<b>Помощь</b>\n\nНе нашли нужную запчасть? Позвоните в магазин, там подскажут."
NO_PHONES_TEXT = "Не нашли нужную запчасть? Номера магазинов пока не добавлены."


def format_help(contacts: Sequence[StoreContact]) -> str:
    """Экран помощи: у каждого магазина свой адрес и номер."""
    if not contacts:
        return f"<b>Помощь</b>\n\n{NO_PHONES_TEXT}"
    blocks = [HELP_TEXT]
    for store in contacts:
        lines = [f"🏪 <b>{escape(store.name)}</b>"]
        place = ", ".join(part for part in (store.city, store.address) if part)
        if place:
            lines.append(escape(place))
        lines.append(f"📞 {escape(store.phone)}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)
