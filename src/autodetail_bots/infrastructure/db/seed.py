import argparse
import asyncio
import random
from decimal import Decimal

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.config import DbSettings
from autodetail_bots.infrastructure.db.models import (
    Inventory,
    Product,
    ProductCategory,
    ProductCharacteristic,
    ProductFitment,
    ProductImage,
    ProductPrice,
    Store,
    User,
    VehicleEngine,
    VehicleMake,
    VehicleModel,
)
from autodetail_bots.infrastructure.db.seed_data import CATEGORIES, PRODUCTS, STORES, VEHICLES, ProductSpec, Tree
from autodetail_bots.infrastructure.db.session import (
    create_engine,
    create_session_factory,
)

__all__ = ["PRODUCTS", "reset", "seed"]


async def _add_categories(session: AsyncSession, tree: Tree, parent_id: int | None, ids: dict[str, int]) -> None:
    children = tree if isinstance(tree, dict) else dict.fromkeys(tree, [])
    for name, subtree in children.items():
        category = ProductCategory(name=name, parent_id=parent_id)
        session.add(category)
        await session.flush()
        ids[name] = category.id
        await _add_categories(session, subtree, category.id, ids)


def _stock_rows(
    spec: ProductSpec,
    product_id: int,
    stores: list[Store],
    characteristic_ids: list[int | None],
    rng: random.Random,
) -> list[Inventory]:
    rows = []
    for index, store in enumerate(stores):
        for characteristic_id in characteristic_ids:
            quantity: int | None
            available: int | None = None
            if spec.stock == "none":
                quantity = 0
            elif spec.stock == "all":
                quantity = rng.randint(3, 20)
            elif spec.stock == "edge":
                # минус бывает в учётных системах: покупателю он показывается как «нет в наличии»
                quantity, available = [(-2, None), (5, 2), (3, None)][index % 3]
            elif rng.random() < 0.25:  # часть товаров в магазине вообще не заведена
                continue
            else:
                quantity = rng.choice([0, 0, 1, 2, 3, 5, 8, 12])
                if quantity > 1 and rng.random() < 0.15:  # часть остатка в резерве
                    available = quantity - rng.randint(1, quantity - 1)
            rows.append(
                Inventory(
                    product_id=product_id,
                    store_id=store.id,
                    characteristic_id=characteristic_id,
                    quantity=quantity,
                    available_quantity=available,
                )
            )
    return rows


async def seed(session: AsyncSession) -> None:
    if await session.scalar(select(func.count()).select_from(VehicleMake)):
        print("В базе уже есть данные, сид пропущен. Чтобы залить заново: --reset")
        return

    model_ids: dict[tuple[str, str], int] = {}
    for make_name, models in VEHICLES.items():
        make = VehicleMake(name=make_name)
        session.add(make)
        await session.flush()
        for model_name, engines in models.items():
            model = VehicleModel(make_id=make.id, name=model_name)
            session.add(model)
            await session.flush()
            model_ids[(make_name, model_name)] = model.id
            for code, fuel, displacement in engines:
                session.add(
                    VehicleEngine(
                        model_id=model.id,
                        name=f"{displacement} л, {fuel} ({code})",
                        engine_code=code,
                        fuel_type=fuel,
                        displacement=Decimal(displacement),
                    )
                )

    category_ids: dict[str, int] = {}
    await _add_categories(session, CATEGORIES, None, category_ids)

    stores = [Store(**data) for data in STORES]
    session.add_all(stores)
    await session.flush()

    rng = random.Random(42)
    for spec in PRODUCTS:
        product = Product(
            article=spec.article,
            name=spec.name,
            manufacturer=spec.manufacturer,
            category_id=category_ids[spec.category],
            is_active=spec.is_active,
        )
        session.add(product)
        await session.flush()
        if spec.price is not None:
            session.add(ProductPrice(product_id=product.id, amount=Decimal(spec.price)))
        for make_name, model_name, year_from, year_to in spec.fitments:
            session.add(
                ProductFitment(
                    product_id=product.id,
                    model_id=model_ids[(make_name, model_name)],
                    year_from=year_from,
                    year_to=year_to,
                )
            )

        characteristic_ids: list[int | None] = [None]
        if spec.variants:
            characteristic_ids = []
            for variant in spec.variants:
                characteristic = ProductCharacteristic(product_id=product.id, name=variant.name)
                session.add(characteristic)
                await session.flush()
                session.add(
                    ProductPrice(
                        product_id=product.id,
                        characteristic_id=characteristic.id,
                        amount=Decimal(variant.price),
                    )
                )
                characteristic_ids.append(characteristic.id)
        session.add_all(_stock_rows(spec, product.id, stores, characteristic_ids, rng))

    await session.commit()
    print(f"Тестовые данные добавлены: товаров {len(PRODUCTS)}, магазинов {len(STORES)}.")


async def reset(session: AsyncSession) -> None:
    """Удаляет каталог, магазины, остатки и справочник автомобилей. Пользователи остаются без автомобиля."""
    await session.execute(update(User).values(model_id=None, year=None, engine_id=None))
    for table in (
        Inventory,
        ProductImage,
        ProductPrice,
        ProductCharacteristic,
        ProductFitment,
        Product,
        ProductCategory,
        Store,
        VehicleEngine,
        VehicleModel,
        VehicleMake,
    ):
        await session.execute(delete(table))
    await session.commit()


async def main(do_reset: bool) -> None:
    engine = create_engine(DbSettings().database_url)
    session_factory = create_session_factory(engine)
    async with session_factory() as session:
        if do_reset:
            await reset(session)
            print("Каталог, магазины, остатки и автомобили удалены.")
        await seed(session)
    await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Тестовые данные для бота")
    parser.add_argument("--reset", action="store_true", help="сначала удалить каталог, магазины, остатки и автомобили")
    parser.add_argument("--yes", action="store_true", help="не спрашивать подтверждение для --reset")
    args = parser.parse_args()
    if args.reset and not args.yes:
        answer = input("Будут удалены товары, остатки, магазины и справочник автомобилей. Введи YES: ")
        if answer.strip() != "YES":
            raise SystemExit("Отменено.")
    asyncio.run(main(args.reset))
