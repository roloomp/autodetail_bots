from dataclasses import dataclass
from typing import Protocol

from autodetail_bots.domain.compatibility import Compatibility, Fitment, check_compatibility
from autodetail_bots.domain.entities import Product, StoreStock, Vehicle


class ProductSource(Protocol):
    async def get_product(self, product_id: int) -> Product | None: ...

    async def get_fitments(self, product_id: int) -> list[Fitment]: ...

    async def get_stock(self, product_id: int) -> list[StoreStock]: ...


@dataclass(frozen=True)
class ProductCard:
    product: Product
    compatibility: Compatibility
    stock: list[StoreStock]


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