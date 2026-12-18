from dataclasses import dataclass
from typing import Protocol

from autodetail_bots.application.product_card import UserSource
from autodetail_bots.domain.compatibility import Compatibility, Fitment, check_compatibility
from autodetail_bots.domain.entities import Product
from autodetail_bots.domain.pagination import PAGE_SIZE, clamp_page, page_count


class ProductListSource(Protocol):
    async def count_search(self, query: str) -> int: ...

    async def search_products(self, query: str, limit: int, offset: int) -> list[Product]: ...

    async def count_products(self, category_id: int) -> int: ...

    async def list_products(self, category_id: int, limit: int, offset: int) -> list[Product]: ...

    async def get_fitments_for(self, product_ids: list[int]) -> dict[int, list[Fitment]]: ...


@dataclass(frozen=True)
class ListedProduct:
    product: Product
    compatibility: Compatibility | None = None  # None, если автомобиль не выбран


@dataclass(frozen=True)
class ProductPage:
    items: list[ListedProduct]
    number: int
    pages: int
    total: int = 0
    vehicle_label: str | None = None  # автомобиль, для которого посчитаны статусы

    @property
    def has_statuses(self) -> bool:
        return any(item.compatibility is not None for item in self.items)


async def _with_compatibility(
    source: ProductListSource,
    users: UserSource,
    telegram_id: int,
    products: list[Product],
) -> tuple[list[ListedProduct], str | None]:
    """Товары со статусами совместимости и подписью автомобиля. Без автомобиля статусов нет."""
    saved = await users.get_vehicle(telegram_id)
    if saved is None:
        return [ListedProduct(p) for p in products], None
    fitments = await source.get_fitments_for([p.id for p in products])
    items = [
        ListedProduct(p, check_compatibility(fitments.get(p.id, []), saved.model_id, saved.year)) for p in products
    ]
    return items, saved.label


async def search_page(
    source: ProductListSource,
    users: UserSource,
    telegram_id: int,
    query: str,
    page: int,
) -> ProductPage | None:
    """Страница результатов поиска. None, если по запросу ничего нет."""
    total = await source.count_search(query)
    if total == 0:
        return None
    pages = page_count(total)
    number = clamp_page(page, pages)
    products = await source.search_products(query, PAGE_SIZE, (number - 1) * PAGE_SIZE)
    items, label = await _with_compatibility(source, users, telegram_id, products)
    return ProductPage(items, number, pages, total, label)


async def category_page(
    source: ProductListSource,
    users: UserSource,
    telegram_id: int,
    category_id: int,
    page: int,
) -> ProductPage | None:
    """Страница товаров категории. None, если в категории нет товаров."""
    total = await source.count_products(category_id)
    if total == 0:
        return None
    pages = page_count(total)
    number = clamp_page(page, pages)
    products = await source.list_products(category_id, PAGE_SIZE, (number - 1) * PAGE_SIZE)
    items, label = await _with_compatibility(source, users, telegram_id, products)
    return ProductPage(items, number, pages, total, label)
