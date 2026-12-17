from collections.abc import Iterable
from decimal import Decimal


def sellable_quantity(rows: Iterable[tuple[Decimal, Decimal | None]]) -> int:
    """Сколько единиц товара можно показать покупателю. rows: пары (фактический остаток, доступный или None).

    Каждая строка (вариант товара) считается отдельно: отрицательный остаток одного варианта не уменьшает
    остаток другого. Берётся меньшее из фактического и доступного, отрицательное превращается в 0,
    дробная часть суммы отбрасывается.
    """
    total = Decimal(0)
    for quantity, available in rows:
        usable = quantity if available is None else min(quantity, available)
        total += max(usable, Decimal(0))
    return int(total)
