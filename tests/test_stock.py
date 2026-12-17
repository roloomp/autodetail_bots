from decimal import Decimal

import pytest

from autodetail_bots.domain.stock import sellable_quantity


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        ([], 0),
        ([("5", None)], 5),
        ([("-3", None)], 0),
        ([("-3", "4")], 0),  # физически товара нет
        ([("10", "-1")], 0),  # всё зарезервировано с превышением
        ([("10", "4")], 4),
        ([("4", "10")], 4),
        ([("5", None), ("-2", None)], 5),  # минус одного варианта не уменьшает другой
        ([("0.5", None)], 0),
        ([("2.5", None), ("0.5", None)], 3),
    ],
)
def test_sellable_quantity(rows, expected):
    parsed = [(Decimal(q), None if a is None else Decimal(a)) for q, a in rows]
    assert sellable_quantity(parsed) == expected
