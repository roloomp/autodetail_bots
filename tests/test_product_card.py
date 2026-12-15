import asyncio
from decimal import Decimal

from autodetail_bots.application.product_card import build_product_card, open_product_card
from autodetail_bots.domain.compatibility import Compatibility, Fitment
from autodetail_bots.domain.entities import Product, SavedVehicle, StoreStock, Vehicle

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


class FakeUsers:
    def __init__(self, saved: SavedVehicle | None) -> None:
        self._saved = saved

    async def get_vehicle(self, telegram_id: int) -> SavedVehicle | None:
        return self._saved


SAVED = SavedVehicle(model_id=5, year=2015, engine_id=None, label="Toyota Camry, 2015")


def test_open_card_without_saved_vehicle():
    source = FakeSource(PRODUCT, [Fitment(5, 2000, 2020)])
    card = asyncio.run(open_product_card(source, FakeUsers(None), 100, 1))
    assert card is not None
    assert card.compatibility == Compatibility.UNKNOWN
    assert card.vehicle_label is None


def test_open_card_with_matching_saved_vehicle():
    source = FakeSource(PRODUCT, [Fitment(5, 2000, 2020)])
    card = asyncio.run(open_product_card(source, FakeUsers(SAVED), 100, 1))
    assert card is not None
    assert card.compatibility == Compatibility.YES
    assert card.vehicle_label == "Toyota Camry, 2015"


def test_open_card_with_other_saved_vehicle():
    source = FakeSource(PRODUCT, [Fitment(6, 2000, 2020)])
    card = asyncio.run(open_product_card(source, FakeUsers(SAVED), 100, 1))
    assert card is not None
    assert card.compatibility == Compatibility.NO


def test_open_card_product_not_found():
    card = asyncio.run(open_product_card(FakeSource(None, []), FakeUsers(SAVED), 100, 1))
    assert card is None
