from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, ScalarSelect, Select, and_, case, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from autodetail_bots.domain.compatibility import Fitment
from autodetail_bots.domain.entities import Category, Option, Product, SavedVehicle, StoreContact, StoreStock
from autodetail_bots.domain.stock import sellable_quantity
from autodetail_bots.infrastructure.db import models as m


def _filled(column: InstrumentedAttribute[str] | InstrumentedAttribute[str | None]) -> ColumnElement[str | None]:
    """Значение без пробелов по краям; NULL вместо пустой строки."""
    return func.nullif(func.btrim(column, " \t\r\n\u00a0"), "")


_NAME = func.coalesce(_filled(m.Product.name), _filled(m.Product.full_name), "Без названия")
_MANUFACTURER = func.coalesce(_filled(m.Product.manufacturer), _filled(m.Product.brand), "")
_ARTICLE = func.coalesce(_filled(m.Product.article), "")
_VISIBLE = m.Product.is_active.is_(True)


def _latest_price(characteristic: ColumnElement[bool]) -> Select[tuple[Decimal | None]]:
    """Последняя вступившая в силу розничная цена в рублях. Нулевая или отрицательная даёт NULL.

    Отбор по знаку идёт после выбора последней записи: если цену обнулили, старая не возвращается.
    """
    return (
        select(case((m.ProductPrice.amount > 0, m.ProductPrice.amount)).label("amount"))
        .where(
            m.ProductPrice.product_id == m.Product.id,
            characteristic,
            m.ProductPrice.price_type == m.RETAIL_PRICE,
            m.ProductPrice.currency == m.CURRENCY_RUB,
            m.ProductPrice.valid_from <= func.now(),
        )
        .order_by(m.ProductPrice.valid_from.desc())
        .limit(1)
    )


def _base_price() -> ScalarSelect[Decimal | None]:
    return _latest_price(m.ProductPrice.characteristic_id.is_(None)).correlate(m.Product).scalar_subquery()


def _variant_price() -> ScalarSelect[Decimal | None]:
    """Минимальная действующая цена среди характеристик товара."""
    latest = (
        _latest_price(m.ProductPrice.characteristic_id == m.ProductCharacteristic.id)
        .correlate(m.Product, m.ProductCharacteristic)
        .scalar_subquery()
    )
    return (
        select(func.min(latest))
        .where(m.ProductCharacteristic.product_id == m.Product.id)
        .correlate(m.Product)
        .scalar_subquery()
    )


def _select_products() -> tuple[Select[*tuple[Any, ...]], ColumnElement[Any]]:
    """Запрос видимых товаров со всеми полями для показа и выражение цены для сортировки."""
    base = _base_price()
    price = func.coalesce(base, _variant_price())
    stmt = select(
        m.Product.id,
        _ARTICLE,
        _NAME,
        _MANUFACTURER,
        price,
        m.Product.category_id,
        and_(base.is_(None), price.is_not(None)),
    ).where(_VISIBLE)
    return stmt, price


class CatalogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_makes(self) -> list[Option]:
        rows = await self._session.execute(select(m.VehicleMake).order_by(m.VehicleMake.name))
        return [Option(r.id, r.name) for r in rows.scalars()]

    async def list_models(self, make_id: int) -> list[Option]:
        stmt = select(m.VehicleModel).where(m.VehicleModel.make_id == make_id).order_by(m.VehicleModel.name)
        rows = await self._session.execute(stmt)
        return [Option(r.id, r.name) for r in rows.scalars()]

    async def list_engines(self, model_id: int) -> list[Option]:
        stmt = select(m.VehicleEngine).where(m.VehicleEngine.model_id == model_id).order_by(m.VehicleEngine.name)
        rows = await self._session.execute(stmt)
        return [Option(r.id, r.name) for r in rows.scalars()]

    async def get_category(self, category_id: int) -> Category | None:
        row = await self._session.get(m.ProductCategory, category_id)
        return Category(row.id, row.name, row.parent_id) if row else None

    async def list_categories(self, parent_id: int | None = None) -> list[Option]:
        """Корневые категории (parent_id=None) или подкатегории. Пустой список значит, что это конечная категория."""
        condition = (
            m.ProductCategory.parent_id.is_(None) if parent_id is None else m.ProductCategory.parent_id == parent_id
        )
        rows = await self._session.execute(select(m.ProductCategory).where(condition).order_by(m.ProductCategory.name))
        return [Option(r.id, r.name) for r in rows.scalars()]

    async def count_products(self, category_id: int) -> int:
        stmt = select(func.count()).select_from(m.Product).where(m.Product.category_id == category_id, _VISIBLE)
        return (await self._session.execute(stmt)).scalar_one()

    async def list_products(self, category_id: int, limit: int, offset: int = 0) -> list[Product]:
        return await self._page(m.Product.category_id == category_id, limit, offset)

    async def count_search(self, query: str) -> int:
        stmt = select(func.count()).select_from(m.Product).where(self._search_condition(query), _VISIBLE)
        return (await self._session.execute(stmt)).scalar_one()

    async def search_products(self, query: str, limit: int, offset: int = 0) -> list[Product]:
        return await self._page(self._search_condition(query), limit, offset)

    async def _page(self, condition: ColumnElement[bool], limit: int, offset: int) -> list[Product]:
        # id в сортировке нужен, чтобы товары с одинаковыми названием и ценой не прыгали между страницами
        stmt, price = _select_products()
        stmt = stmt.where(condition).order_by(_NAME, price.asc().nulls_last(), m.Product.id).limit(limit).offset(offset)
        rows = await self._session.execute(stmt)
        return [Product(*row) for row in rows]

    @staticmethod
    def _search_condition(query: str) -> ColumnElement[bool]:
        escaped = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        return or_(
            m.Product.article.ilike(pattern, escape="\\"),
            m.Product.name.ilike(pattern, escape="\\"),
            m.Product.manufacturer.ilike(pattern, escape="\\"),
            m.Product.brand.ilike(pattern, escape="\\"),
            m.Product.full_name.ilike(pattern, escape="\\"),
        )

    async def get_model_label(self, model_id: int) -> str | None:
        """«Марка Модель» или None, если такой модели нет."""
        stmt = (
            select(m.VehicleMake.name, m.VehicleModel.name)
            .join(m.VehicleMake, m.VehicleMake.id == m.VehicleModel.make_id)
            .where(m.VehicleModel.id == model_id)
        )
        row = (await self._session.execute(stmt)).first()
        return f"{row[0]} {row[1]}" if row else None

    async def get_fitments_for(self, product_ids: list[int]) -> dict[int, list[Fitment]]:
        """Совместимость сразу для всей страницы, чтобы не делать запрос на каждый товар."""
        stmt = select(m.ProductFitment).where(m.ProductFitment.product_id.in_(product_ids))
        result: dict[int, list[Fitment]] = {}
        for r in (await self._session.execute(stmt)).scalars():
            result.setdefault(r.product_id, []).append(Fitment(r.model_id, r.year_from, r.year_to))
        return result

    async def get_product(self, product_id: int) -> Product | None:
        stmt, _ = _select_products()
        row = (await self._session.execute(stmt.where(m.Product.id == product_id))).first()
        return Product(*row) if row else None

    async def get_fitments(self, product_id: int) -> list[Fitment]:
        stmt = select(m.ProductFitment).where(m.ProductFitment.product_id == product_id)
        rows = await self._session.execute(stmt)
        return [Fitment(r.model_id, r.year_from, r.year_to) for r in rows.scalars()]

    async def list_store_contacts(self) -> list[StoreContact]:
        """Работающие магазины, у которых заполнен телефон."""
        stmt = (
            select(
                func.coalesce(_filled(m.Store.name), "Магазин"),
                func.coalesce(_filled(m.Store.address), ""),
                func.coalesce(_filled(m.Store.city), ""),
                _filled(m.Store.phone),
            )
            .where(m.Store.is_active.is_(True), _filled(m.Store.phone).is_not(None))
            .order_by(m.Store.id)
        )
        return [
            StoreContact(name, address, city, phone or "")
            for name, address, city, phone in await self._session.execute(stmt)
        ]

    async def get_stock(self, product_id: int) -> list[StoreStock]:
        """Все работающие магазины с остатком товара. Если записи об остатке нет, считаем 0.

        Характеристики бот пока не показывает, поэтому остатки по всем вариантам товара складываются.
        """
        stmt = (
            select(
                m.Store.id,
                func.coalesce(_filled(m.Store.name), "Магазин"),
                func.coalesce(_filled(m.Store.address), ""),
                func.coalesce(_filled(m.Store.city), ""),
                m.Inventory.quantity,
                m.Inventory.available_quantity,
            )
            .select_from(m.Store)
            .outerjoin(
                m.Inventory,
                and_(m.Inventory.store_id == m.Store.id, m.Inventory.product_id == product_id),
            )
            .where(m.Store.is_active.is_(True))
            .order_by(m.Store.id)
        )
        stores: dict[int, tuple[str, str, str]] = {}
        stock: dict[int, list[tuple[Decimal, Decimal | None]]] = {}
        for store_id, name, address, city, quantity, available in await self._session.execute(stmt):
            stores[store_id] = (name, address, city)
            rows = stock.setdefault(store_id, [])
            if quantity is not None:
                rows.append((quantity, available))
        return [StoreStock(*store, sellable_quantity(stock[store_id])) for store_id, store in stores.items()]


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_vehicle(self, telegram_id: int) -> SavedVehicle | None:
        stmt = (
            select(m.User.model_id, m.User.year, m.User.engine_id, m.VehicleMake.name, m.VehicleModel.name)
            .join(m.VehicleModel, m.VehicleModel.id == m.User.model_id)
            .join(m.VehicleMake, m.VehicleMake.id == m.VehicleModel.make_id)
            .where(m.User.telegram_id == telegram_id)
        )
        row = (await self._session.execute(stmt)).first()
        if row is None or row.year is None:
            return None
        return SavedVehicle(row.model_id, row.year, row.engine_id, f"{row[3]} {row[4]}, {row.year}")

    async def save_vehicle(self, telegram_id: int, model_id: int, year: int, engine_id: int | None) -> None:
        """Запоминает автомобиль пользователя. Коммит делает DbSessionMiddleware после успешного хендлера."""
        values = {"model_id": model_id, "year": year, "engine_id": engine_id}
        stmt = (
            pg_insert(m.User)
            .values(telegram_id=telegram_id, **values)
            .on_conflict_do_update(index_elements=[m.User.telegram_id], set_=values)
        )
        await self._session.execute(stmt)

    async def clear_vehicle(self, telegram_id: int) -> None:
        """Забывает автомобиль пользователя: дальше бот работает без привязки к нему."""
        stmt = update(m.User).where(m.User.telegram_id == telegram_id).values(model_id=None, year=None, engine_id=None)
        await self._session.execute(stmt)
