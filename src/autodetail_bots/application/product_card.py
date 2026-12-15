from dataclasses import dataclass, replace
from typing import Protocol

from autodetail_bots.domain.compatibility import Compatibility, Fitment, check_compatibility
from autodetail_bots.domain.entities import Product, SavedVehicle, StoreStock, Vehicle


class ProductSource(Protocol):
    async def get_product(self, product_id: int) -> Product | None: ...

    async def get_fitments(self, product_id: int) -> list[Fitment]: ...

    async def get_stock(self, product_id: int) -> list[StoreStock]: ...


class UserSource(Protocol):
    async def get_vehicle(self, telegram_id: int) -> SavedVehicle | None: ...


@dataclass(frozen=True)
class ProductCard:
    product: Product
    compatibility: Compatibility
    stock: list[StoreStock]
    vehicle_label: str | None = None  # например, «Toyota Camry, 2018»; None, если автомобиль не выбран


async def build_product_card(source: ProductSource, product_id: int, vehicle: Vehicle | None) -> ProductCard | None:
    product = await source.get_product(product_id)
    if product is None:
        return None

    if vehicle is None:
        compatibility = Compatibility.UNKNOWN
    else:
        fitments = await source.get_fitments(product_id)
        compatibility = check_compatibility(fitments, vehicle.model_id, vehicle.year)

    stock = await source.get_stock(product_id)
    return ProductCard(product, compatibility, stock)


async def open_product_card(
    source: ProductSource,
    users: UserSource,
    telegram_id: int,
    product_id: int,
) -> ProductCard | None:
    """Карточка товара с учётом автомобиля, который пользователь выбрал раньше."""
    saved = await users.get_vehicle(telegram_id)
    vehicle = Vehicle(saved.model_id, saved.year) if saved else None

    card = await build_product_card(source, product_id, vehicle)
    if card is None or saved is None:
        return card
    return replace(card, vehicle_label=saved.label)
