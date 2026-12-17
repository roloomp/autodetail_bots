import asyncio
import random
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.config import DbSettings
from autodetail_bots.infrastructure.db.models import (
    Inventory,
    Product,
    ProductCategory,
    ProductFitment,
    ProductPrice,
    Store,
    VehicleEngine,
    VehicleMake,
    VehicleModel,
)
from autodetail_bots.infrastructure.db.session import (
    create_engine,
    create_session_factory,
)

# марка -> модель -> двигатели (код, топливо, объём)
VEHICLES = {
    "Toyota": {
        "Land Cruiser Prado": [("1GR-FE", "бензин", "4.0"), ("1KD-FTV", "дизель", "3.0")],
        "RAV4": [("2AZ-FE", "бензин", "2.4")],
        "Camry": [("2AR-FE", "бензин", "2.5")],
        "Corolla": [("1NZ-FE", "бензин", "1.5")],
        "Hilux": [("1GD-FTV", "дизель", "2.8")],
    },
    "Mitsubishi": {
        "L200": [("4D56", "дизель", "2.5")],
        "Pajero": [("6G72", "бензин", "3.0")],
        "Outlander": [("4B12", "бензин", "2.4")],
    },
    "Nissan": {
        "X-Trail": [("QR25DE", "бензин", "2.5")],
        "Patrol": [("TB48DE", "бензин", "4.8")],
    },
    "Subaru": {
        "Forester": [("EJ20", "бензин", "2.0")],
        "Outback": [("FB25", "бензин", "2.5")],
    },
    "УАЗ": {
        "Patriot": [("ZMZ-409", "бензин", "2.7")],
        "Буханка": [("ZMZ-409", "бензин", "2.7")],
    },
    "Lada": {
        "Niva Legend": [("21214", "бензин", "1.7")],
        "Granta": [("11186", "бензин", "1.6")],
        "Vesta": [("21129", "бензин", "1.6")],
    },
    "Hyundai": {
        "Solaris": [("G4FC", "бензин", "1.6")],
        "Creta": [("G4FG", "бензин", "1.6")],
    },
    "Kia": {
        "Rio": [("G4FC", "бензин", "1.6")],
        "Sportage": [("G4NA", "бензин", "2.0")],
    },
}

# категория -> подкатегории
CATEGORIES = {
    "Двигатель": ["Масляные фильтры", "Свечи зажигания", "Свечи накаливания"],
    "Тормозная система": ["Тормозные колодки", "Тормозные диски"],
    "Подвеска": ["Амортизаторы"],
    "Электрика": ["Аккумуляторы"],
    "Масла и жидкости": ["Моторные масла", "Антифриз"],
}

STORES = [
    {"name": "Автодеталь — Центр", "address": "ул. Тестовая, 1", "city": "Якутск", "phone": None},
    {"name": "Автодеталь — Автовокзал", "address": "ул. Тестовая, 2", "city": "Якутск", "phone": None},
    {"name": "Автодеталь — 202 мкр", "address": "ул. Тестовая, 3", "city": "Якутск", "phone": None},
]

# артикул, название, производитель, цена, подкатегория, совместимость (марка, модель, год от, год до)
# пустая совместимость = данных нет, на таких товарах проверяется статус «Неизвестно»
FitmentRow = tuple[str, str, int, int | None]  # марка, модель, год от, год до
ProductRow = tuple[str, str, str, str, str, list[FitmentRow]]

PRODUCTS: list[ProductRow] = [
    (
        "OF-1001",
        "Масляный фильтр",
        "Toyota",
        "650",
        "Масляные фильтры",
        [("Toyota", "Land Cruiser Prado", 2009, 2023), ("Toyota", "Hilux", 2015, None)],
    ),
    (
        "OF-1002",
        "Масляный фильтр",
        "Mitsubishi",
        "540",
        "Масляные фильтры",
        [("Mitsubishi", "L200", 2005, 2015), ("Mitsubishi", "Pajero", 2000, 2020)],
    ),
    (
        "OF-1003",
        "Масляный фильтр",
        "Hyundai",
        "430",
        "Масляные фильтры",
        [("Hyundai", "Solaris", 2010, 2022), ("Kia", "Rio", 2011, 2022), ("Hyundai", "Creta", 2016, None)],
    ),
    (
        "OF-1004",
        "Масляный фильтр",
        "MANN-FILTER",
        "780",
        "Масляные фильтры",
        [("Subaru", "Forester", 2008, 2018), ("Subaru", "Outback", 2009, 2019)],
    ),
    (
        "SP-2001",
        "Свечи зажигания (комплект 4 шт.)",
        "NGK",
        "1900",
        "Свечи зажигания",
        [("Toyota", "RAV4", 2005, 2012), ("Toyota", "Camry", 2006, 2017)],
    ),
    (
        "SP-2002",
        "Свечи зажигания (комплект 4 шт.)",
        "Bosch",
        "1500",
        "Свечи зажигания",
        [("Lada", "Granta", 2011, None), ("Lada", "Vesta", 2015, None), ("Lada", "Niva Legend", 2000, None)],
    ),
    (
        "GP-3001",
        "Свечи накаливания (комплект 4 шт.)",
        "Denso",
        "4800",
        "Свечи накаливания",
        [("Mitsubishi", "L200", 2005, 2015), ("Toyota", "Hilux", 2015, None)],
    ),
    (
        "BP-4001",
        "Тормозные колодки передние",
        "Sangsin Brake",
        "2600",
        "Тормозные колодки",
        [("Hyundai", "Solaris", 2010, 2022), ("Kia", "Rio", 2011, 2022)],
    ),
    (
        "BP-4002",
        "Тормозные колодки передние",
        "Brembo",
        "5400",
        "Тормозные колодки",
        [("Toyota", "Land Cruiser Prado", 2009, 2023), ("Toyota", "RAV4", 2013, None)],
    ),
    (
        "BD-4101",
        "Тормозной диск передний",
        "TRW",
        "4100",
        "Тормозные диски",
        [("Nissan", "X-Trail", 2007, 2014), ("Subaru", "Forester", 2008, 2018)],
    ),
    (
        "SH-5001",
        "Амортизатор передний",
        "KYB",
        "6200",
        "Амортизаторы",
        [("Toyota", "Camry", 2011, 2017), ("Nissan", "X-Trail", 2007, 2014)],
    ),
    ("SH-5002", "Амортизатор задний", "Sachs", "3900", "Амортизаторы", [("УАЗ", "Patriot", 2005, None)]),
    ("BT-6001", "Аккумулятор 60 Ah", "Varta", "9800", "Аккумуляторы", []),
    ("OL-7001", "Моторное масло 5W-30, 4 л", "Mobil", "4200", "Моторные масла", []),
    ("AF-7002", "Антифриз G12, 5 л", "Sintec", "1100", "Антифриз", []),
]


async def seed(session: AsyncSession) -> None:
    if await session.scalar(select(func.count()).select_from(VehicleMake)):
        print("В базе уже есть данные, сид пропущен.")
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
    for parent_name, children in CATEGORIES.items():
        parent = ProductCategory(name=parent_name)
        session.add(parent)
        await session.flush()
        for child_name in children:
            child = ProductCategory(name=child_name, parent_id=parent.id)
            session.add(child)
            await session.flush()
            category_ids[child_name] = child.id

    stores = [Store(**data) for data in STORES]
    session.add_all(stores)
    await session.flush()

    rng = random.Random(42)
    for article, name, manufacturer, price, category, fitments in PRODUCTS:
        product = Product(
            article=article,
            name=name,
            manufacturer=manufacturer,
            category_id=category_ids[category],
        )
        session.add(product)
        await session.flush()
        session.add(ProductPrice(product_id=product.id, amount=Decimal(price)))
        for make_name, model_name, year_from, year_to in fitments:
            session.add(
                ProductFitment(
                    product_id=product.id,
                    model_id=model_ids[(make_name, model_name)],
                    year_from=year_from,
                    year_to=year_to,
                )
            )
        for store in stores:
            if rng.random() < 0.25:  # часть товаров в магазине вообще не заведена
                continue
            session.add(
                Inventory(
                    product_id=product.id,
                    store_id=store.id,
                    quantity=rng.choice([0, 0, 1, 2, 3, 5, 8, 12]),
                )
            )

    await session.commit()
    print("Тестовые данные добавлены.")


async def main() -> None:
    engine = create_engine(DbSettings().database_url)
    session_factory = create_session_factory(engine)
    async with session_factory() as session:
        await seed(session)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
