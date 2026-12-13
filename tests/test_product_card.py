import asyncio
from decimal import Decimal

from autodetail_bots.application.product_card import build_product_card
from autodetail_bots.domain.compatibility import Compatibility, Fitment
from autodetail_bots.domain.entities import Product, StoreStock, Vehicle

PRODUCT = Product(1, "OF-1", "Масляный фильтр", "Toyota", Decimal("650"), 10)
STOCK = [StoreStock("Магазин 1", "ул. Тестовая, 1", "Якутск", 3)]


class FakeSource:
    def __init__(self, product: Product | None, fitments: list[Fitment]) -> None:
        self._product = product
        self._fitments = fitments

    async def get_product(self, product_id: int) -> Product | None:
        return self._product

    async def get_fitments(self, product_id: int) -> list[Fitment]:
        return self._fitments

    async def get_stock(self, product_id: int) -> list[StoreStock]:
        return STOCK


def test_product_not_found():
    card = asyncio.run(build_product_card(FakeSource(None, []), 1, None))
    assert card is None


def test_no_vehicle_is_unknown_even_with_fitments():
    source = FakeSource(PRODUCT, [Fitment(5, 2000, None)])
    card = asyncio.run(build_product_card(source, 1, None))
    assert card is not None
    assert card.compatibility == Compatibility.UNKNOWN
    assert card.stock == STOCK


def test_matching_vehicle_is_yes():
    source = FakeSource(PRODUCT, [Fitment(5, 2000, 2020)])
    card = asyncio.run(build_product_card(source, 1, Vehicle(5, 2015)))
    assert card is not None
    assert card.compatibility == Compatibility.YES


def test_other_vehicle_is_no():
    source = FakeSource(PRODUCT, [Fitment(5, 2000, 2020)])
    card = asyncio.run(build_product_card(source, 1, Vehicle(6, 2015)))
    assert card is not None
    assert card.compatibility == Compatibility.NO


def test_product_without_fitments_is_unknown():
    card = asyncio.run(build_product_card(FakeSource(PRODUCT, []), 1, Vehicle(5, 2015)))
    assert card is not None
    assert card.compatibility == Compatibility.UNKNOWN