from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.domain.compatibility import Fitment
from autodetail_bots.domain.entities import Category, Option, Product, SavedVehicle, StoreStock
from autodetail_bots.infrastructure.db import models as m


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
        stmt = select(func.count()).select_from(m.Product).where(m.Product.category_id == category_id)
        return (await self._session.execute(stmt)).scalar_one()

    async def list_products(self, category_id: int, limit: int, offset: int = 0) -> list[Product]:
        return await self._page(m.Product.category_id == category_id, limit, offset)

    async def count_search(self, query: str) -> int:
        stmt = select(func.count()).select_from(m.Product).where(self._search_condition(query))
        return (await self._session.execute(stmt)).scalar_one()

    async def search_products(self, query: str, limit: int, offset: int = 0) -> list[Product]:
        return await self._page(self._search_condition(query), limit, offset)

    async def _page(self, condition: ColumnElement[bool], limit: int, offset: int) -> list[Product]:
        # id в сортировке нужен, чтобы товары с одинаковыми названием и ценой не прыгали между страницами
        stmt = (
            select(m.Product)
            .where(condition)
            .order_by(m.Product.name, m.Product.price, m.Product.id)
            .limit(limit)
            .offset(offset)
        )
        rows = await self._session.execute(stmt)
        return [self._to_product(r) for r in rows.scalars()]

    @staticmethod
    def _search_condition(query: str) -> ColumnElement[bool]:
        escaped = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        return or_(
            m.Product.article.ilike(pattern, escape="\\"),
            m.Product.name.ilike(pattern, escape="\\"),
            m.Product.manufacturer.ilike(pattern, escape="\\"),
        )

    async def model_exists(self, model_id: int) -> bool:
        return await self._session.get(m.VehicleModel, model_id) is not None

    async def get_fitments_for(self, product_ids: list[int]) -> dict[int, list[Fitment]]:
        """Совместимость сразу для всей страницы, чтобы не делать запрос на каждый товар."""
        stmt = select(m.ProductFitment).where(m.ProductFitment.product_id.in_(product_ids))
        result: dict[int, list[Fitment]] = {}
        for r in (await self._session.execute(stmt)).scalars():
            result.setdefault(r.product_id, []).append(Fitment(r.model_id, r.year_from, r.year_to))
        return result

    async def get_product(self, product_id: int) -> Product | None:
        row = await self._session.get(m.Product, product_id)
        return self._to_product(row) if row else None

    async def get_fitments(self, product_id: int) -> list[Fitment]:
        stmt = select(m.ProductFitment).where(m.ProductFitment.product_id == product_id)
        rows = await self._session.execute(stmt)
        return [Fitment(r.model_id, r.year_from, r.year_to) for r in rows.scalars()]

    async def get_stock(self, product_id: int) -> list[StoreStock]:
        """Все магазины с остатком товара. Если записи об остатке нет, считаем 0."""
        stmt = (
            select(m.Store.name, m.Store.address, m.Store.city, func.coalesce(m.Inventory.quantity, 0))
            .select_from(m.Store)
            .outerjoin(
                m.Inventory,
                and_(m.Inventory.store_id == m.Store.id, m.Inventory.product_id == product_id),
            )
            .order_by(m.Store.id)
        )
        rows = await self._session.execute(stmt)
        return [StoreStock(*row) for row in rows.all()]

    @staticmethod
    def _to_product(row: m.Product) -> Product:
        return Product(row.id, row.article, row.name, row.manufacturer, row.price, row.category_id)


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
