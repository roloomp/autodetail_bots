"""Миграции и репозиторий на настоящем PostgreSQL.

Запускаются, только если задан TEST_DATABASE_URL. Тесты создают отдельную временную базу и после себя
удаляют только её; в базе из TEST_DATABASE_URL ничего не меняется. Пользователю нужно право CREATEDB.
"""

import asyncio
import os
import subprocess
import sys
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import make_url, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

from autodetail_bots.infrastructure.db import models as m
from autodetail_bots.infrastructure.db.repositories import CatalogRepository, UserRepository
from autodetail_bots.infrastructure.db.seed import PRODUCTS, reset, seed
from autodetail_bots.infrastructure.db.seed_data import STORES
from autodetail_bots.infrastructure.db.session import create_engine, create_session_factory

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_DATABASE_URL, reason="не задан TEST_DATABASE_URL")

ROOT = Path(__file__).resolve().parents[1]
OLD_HEAD = "3f8a1c9d2b47"


async def _execute(url: str, *statements: str, autocommit: bool = False) -> list[Any]:
    engine = create_async_engine(url, isolation_level="AUTOCOMMIT" if autocommit else "READ COMMITTED")
    rows: list[Any] = []
    try:
        async with engine.begin() as connection:
            for statement in statements:
                result = await connection.execute(text(statement))
                rows = list(result.all()) if result.returns_rows else []
    finally:
        await engine.dispose()
    return rows


def sql(url: str, *statements: str) -> list[Any]:
    return asyncio.run(_execute(url, *statements))


def alembic(url: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=ROOT,
        env={**os.environ, "DATABASE_URL": url},
        capture_output=True,
        text=True,
    )


def migrate(url: str, *args: str) -> None:
    result = alembic(url, *args)
    assert result.returncode == 0, result.stderr


@pytest.fixture
def url() -> Iterator[str]:
    assert TEST_DATABASE_URL
    name = f"autodetail_test_{uuid.uuid4().hex[:12]}"
    asyncio.run(_execute(TEST_DATABASE_URL, f"CREATE DATABASE {name}", autocommit=True))
    try:
        yield make_url(TEST_DATABASE_URL).set(database=name).render_as_string(hide_password=False)
    finally:
        asyncio.run(_execute(TEST_DATABASE_URL, f"DROP DATABASE {name} WITH (FORCE)", autocommit=True))


OLD_DATA = (
    "INSERT INTO product_categories (id, name) VALUES (1, 'Фильтры')",
    "INSERT INTO products (id, article, name, manufacturer, price, category_id) "
    "VALUES (1, 'A-1', 'Фильтр', 'X', 650.50, 1), (2, 'A-2', 'Фильтр', 'Y', 100, 1)",
    "INSERT INTO stores (id, name, address, city) VALUES (1, 'Центр', 'ул. 1', 'Якутск'), "
    "(2, 'Вокзал', 'ул. 2', 'Якутск')",
    "INSERT INTO inventory (id, product_id, store_id, quantity) VALUES (1, 1, 1, 7)",
)


def snapshot(url: str) -> list[list[Any]]:
    return [
        sql(url, "SELECT id, article, name, manufacturer, price, category_id FROM products ORDER BY id"),
        sql(url, "SELECT id, name, address, city, phone FROM stores ORDER BY id"),
        sql(url, "SELECT id, product_id, store_id, quantity FROM inventory ORDER BY id"),
    ]


def test_migrations_keep_existing_data_both_ways(url):
    migrate(url, "upgrade", OLD_HEAD)
    sql(url, *OLD_DATA)
    before = snapshot(url)

    migrate(url, "upgrade", "head")
    migrate(url, "check")  # модели и миграции не расходятся
    prices = sql(url, "SELECT product_id, amount, price_type, currency FROM product_prices ORDER BY product_id")
    assert prices == [(1, Decimal("650.50"), "retail", "RUB"), (2, Decimal("100.00"), "retail", "RUB")]
    assert sql(url, "SELECT source_system, external_id FROM products WHERE id = 1") == [("manual", None)]
    assert sql(url, "SELECT quantity, available_quantity, characteristic_id FROM inventory") == [(7, None, None)]

    migrate(url, "downgrade", OLD_HEAD)
    assert snapshot(url) == before
    migrate(url, "upgrade", "head")


@pytest.mark.parametrize(
    "new_data",
    [
        (
            "INSERT INTO product_characteristics (id, product_id, name) VALUES (1, 1, 'левый')",
            "INSERT INTO inventory (id, product_id, store_id, characteristic_id, quantity) VALUES (2, 1, 1, 1, 3)",
        ),
        ("INSERT INTO products (id, article, name, manufacturer, category_id) VALUES (3, 'A-3', 'Без цены', 'Z', 1)",),
    ],
)
def test_downgrade_stops_instead_of_losing_data(url, new_data):
    migrate(url, "upgrade", OLD_HEAD)
    sql(url, *OLD_DATA)
    migrate(url, "upgrade", "head")
    sql(url, *new_data)

    result = alembic(url, "downgrade", OLD_HEAD)

    assert result.returncode != 0
    assert "downgrade stopped" in result.stderr
    # откат идёт одной транзакцией: схема осталась новой целиком
    assert sql(url, "SELECT version_num FROM alembic_version") == [("e5c8a1d6f3b4",)]
    assert sql(url, "SELECT count(*) FROM product_images") == [(0,)]


def test_repository_uses_current_price_and_available_stock(url):
    migrate(url, "upgrade", OLD_HEAD)
    sql(url, *OLD_DATA)
    migrate(url, "upgrade", "head")
    now = datetime.now(UTC)

    async def scenario() -> None:
        engine = create_engine(url)
        try:
            async with create_session_factory(engine)() as session:
                variant = m.ProductCharacteristic(id=1, product_id=1, name="левый")
                session.add(variant)
                await session.flush()
                session.add_all(
                    [
                        m.ProductPrice(id=10, product_id=1, amount=Decimal(700), valid_from=now - timedelta(days=1)),
                        m.ProductPrice(id=11, product_id=1, amount=Decimal(900), valid_from=now + timedelta(days=1)),
                        m.ProductPrice(id=12, product_id=1, amount=Decimal(1), price_type="wholesale"),
                        m.ProductPrice(id=13, product_id=1, amount=Decimal(2), currency="USD"),
                        m.ProductPrice(id=14, product_id=1, amount=Decimal(3), characteristic_id=1),
                        m.Product(id=3, article="A-3", name="Фильтр", manufacturer="Z", category_id=1),
                        m.Inventory(
                            id=2, product_id=1, store_id=1, characteristic_id=1, quantity=5, available_quantity=2
                        ),
                    ]
                )
                await session.flush()
                repository = CatalogRepository(session)

                product = await repository.get_product(1)
                assert product is not None
                assert product.price == Decimal(700)
                assert await repository.get_product(999) is None

                listed = await repository.list_products(1, limit=10)
                assert [(p.id, p.price) for p in listed] == [(2, Decimal(100)), (1, Decimal(700)), (3, None)]
                assert [p.id for p in await repository.search_products("фильтр", limit=1, offset=1)] == [1]

                # 7 без характеристики и 2 доступных из 5 по характеристике; одна строка на магазин
                assert [(s.store_name, s.quantity) for s in await repository.get_stock(1)] == [
                    ("Центр", 9),
                    ("Вокзал", 0),
                ]
        finally:
            await engine.dispose()

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "duplicate",
    [
        "INSERT INTO inventory (id, product_id, store_id, quantity) VALUES (2, 1, 1, 1)",
        # характеристика чужого товара
        "INSERT INTO inventory (id, product_id, store_id, characteristic_id, quantity) VALUES (2, 2, 1, 1, 1)",
        "INSERT INTO product_prices (id, product_id, amount, valid_from) VALUES (10, 1, 1, '1970-01-01+00')",
        "INSERT INTO product_images (id, product_id, file_name, mime_type, storage_type, storage_ref, is_primary) "
        "VALUES (2, 1, 'b.jpg', 'image/jpeg', 'local', 'b.jpg', true)",
    ],
)
def test_constraints(url, duplicate):
    migrate(url, "upgrade", OLD_HEAD)
    sql(url, *OLD_DATA)
    migrate(url, "upgrade", "head")
    sql(
        url,
        "INSERT INTO product_characteristics (id, product_id, name) VALUES (1, 1, 'левый')",
        "INSERT INTO product_images (id, product_id, file_name, mime_type, storage_type, storage_ref, is_primary) "
        "VALUES (1, 1, 'a.jpg', 'image/jpeg', 'local', 'a.jpg', true)",
    )

    with pytest.raises(IntegrityError):
        sql(url, duplicate)


def run(url: str, action) -> None:
    """Выполняет action(session) в одной сессии на базе url."""

    async def go() -> None:
        engine = create_engine(url)
        try:
            async with create_session_factory(engine)() as session:
                await action(session)
        finally:
            await engine.dispose()

    asyncio.run(go())


async def category_id(session, name: str) -> int:
    stmt = text("SELECT id FROM product_categories WHERE name = :name")
    return (await session.execute(stmt, {"name": name})).scalar_one()


def test_seed_fills_the_database_and_the_bot_can_read_it(url):
    migrate(url, "upgrade", "head")
    run(url, seed)

    assert sql(url, "SELECT count(*) FROM products") == [(len(PRODUCTS),)]
    assert sql(url, "SELECT count(*) FROM product_prices WHERE characteristic_id IS NULL") == [
        (sum(1 for p in PRODUCTS if p.price is not None),)
    ]

    async def check(session) -> None:
        repository = CatalogRepository(session)
        oil = (
            await session.execute(text("SELECT id FROM product_categories WHERE name = 'Масляные фильтры'"))
        ).scalar_one()
        assert await repository.count_products(oil) == 18
        listed = await repository.list_products(oil, limit=8, offset=16)
        assert len(listed) == 2

        # скрытый товар и пустая категория
        springs = await category_id(session, "Пружины")
        assert await repository.count_products(springs) == 0
        assert await repository.count_search("снята с продажи") == 0

        # цена по запросу и «от» у вариантов
        [no_price] = await repository.search_products("NP-9001", limit=5)
        assert no_price.price is None
        [variants] = await repository.search_products("SH-5101", limit=5)
        assert (variants.price, variants.price_is_from) == (Decimal(6100), True)

        # служебный склад не показывается
        stock = await repository.get_stock(no_price.id)
        assert len(stock) == len(STORES) - 1
        assert "Склад брака" not in [s.store_name for s in stock]

        # отрицательный остаток не виден покупателю, резерв уменьшает доступное
        [edge] = await repository.search_products("BF-9003", limit=5)
        assert [s.quantity for s in await repository.get_stock(edge.id)][:3] == [0, 2, 3]

        [nothing] = await repository.search_products("OL-9004", limit=5)
        assert {s.quantity for s in await repository.get_stock(nothing.id)} == {0}

    run(url, check)


def test_seed_is_skipped_when_data_exists_and_reset_reloads_it(url, capsys):
    migrate(url, "upgrade", "head")
    run(url, seed)
    sql(
        url,
        "INSERT INTO users (telegram_id, model_id, year) SELECT 1, id, 2018 FROM vehicle_models ORDER BY id LIMIT 1",
    )
    sql(
        url,
        "INSERT INTO products (article, name, manufacturer, category_id) "
        "SELECT 'X-1', 'Лишний', 'Z', id FROM product_categories LIMIT 1",
    )
    run(url, seed)  # повторный запуск ничего не добавляет
    assert sql(url, "SELECT count(*) FROM products") == [(len(PRODUCTS) + 1,)]

    run(url, reset)
    assert sql(url, "SELECT count(*) FROM products") == [(0,)]
    assert sql(url, "SELECT model_id, year FROM users") == [(None, None)]  # пользователь остался, автомобиль убран
    run(url, seed)
    assert sql(url, "SELECT count(*) FROM products") == [(len(PRODUCTS),)]


def test_irregular_external_data_is_shown_safely(url):
    migrate(url, "upgrade", "head")
    sql(
        url,
        "INSERT INTO products (id, article, name, full_name, manufacturer, brand, is_active) VALUES "
        "(1, NULL, '  ', 'Полное имя', NULL, 'Марка', true), "
        "(2, 'B-2', 'Обнулённая', NULL, 'Z', NULL, true), "
        "(3, 'C-3', 'Варианты', NULL, 'Z', NULL, true), "
        "(4, 'D-4', 'Удалённая', NULL, 'Z', NULL, false)",
        "INSERT INTO product_characteristics (id, product_id, name) VALUES (1, 3, 'левый'), (2, 3, 'правый')",
        "INSERT INTO product_prices (id, product_id, characteristic_id, amount, valid_from) VALUES "
        "(1, 1, NULL, -5, '2020-01-01+00'), "
        "(2, 2, NULL, 100, '2020-01-01+00'), "
        "(3, 2, NULL, 0, '2021-01-01+00'), "
        "(4, 3, 1, 800, '2020-01-01+00'), "
        "(5, 3, 2, 500, '2020-01-01+00'), "
        "(6, 4, NULL, 10, '2020-01-01+00')",
        "INSERT INTO stores (id, name, address, city, is_active) VALUES "
        "(1, '', NULL, NULL, true), (2, 'Брак', NULL, NULL, false)",
        "INSERT INTO inventory (id, product_id, store_id, characteristic_id, quantity) VALUES "
        "(1, 1, 1, NULL, -4), (2, 3, 1, 1, -2), (3, 3, 1, 2, 2.750), (4, 1, 2, NULL, 9)",
    )

    async def scenario() -> None:
        engine = create_engine(url)
        try:
            async with create_session_factory(engine)() as session:
                repository = CatalogRepository(session)

                blank = await repository.get_product(1)
                assert blank is not None
                assert (blank.article, blank.name, blank.manufacturer) == ("", "Полное имя", "Марка")
                assert (blank.price, blank.price_is_from, blank.category_id) == (None, False, None)

                cancelled = await repository.get_product(2)
                assert cancelled is not None and cancelled.price is None

                variants = await repository.get_product(3)
                assert variants is not None
                assert (variants.price, variants.price_is_from) == (Decimal(500), True)

                assert await repository.get_product(4) is None
                assert await repository.count_search("Удалённая") == 0
                assert [p.id for p in await repository.search_products("марка", limit=10)] == [1]
                assert [p.id for p in await repository.search_products("Полное", limit=10)] == [1]

                for product_id, expected in ((1, 0), (3, 2)):
                    stock = await repository.get_stock(product_id)
                    assert [(s.store_name, s.address, s.quantity) for s in stock] == [("Магазин", "", expected)]
        finally:
            await engine.dispose()

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "new_data",
    [
        "UPDATE inventory SET quantity = 1.5",
        "UPDATE inventory SET quantity = -1",
        "UPDATE products SET article = NULL",
    ],
)
def test_downgrade_keeps_irregular_data(url, new_data):
    migrate(url, "upgrade", OLD_HEAD)
    sql(url, *OLD_DATA)
    migrate(url, "upgrade", "head")
    sql(url, new_data)

    assert alembic(url, "downgrade", OLD_HEAD).returncode != 0
    assert sql(url, "SELECT version_num FROM alembic_version") == [("e5c8a1d6f3b4",)]


def test_user_vehicle_can_be_saved_and_cleared(url):
    migrate(url, "upgrade", "head")
    sql(
        url,
        "INSERT INTO vehicle_makes (id, name) VALUES (1, 'Toyota')",
        "INSERT INTO vehicle_models (id, make_id, name) VALUES (5, 1, 'Camry')",
    )

    async def scenario() -> None:
        engine = create_engine(url)
        try:
            async with create_session_factory(engine)() as session:
                catalog, users = CatalogRepository(session), UserRepository(session)
                assert await catalog.get_model_label(5) == "Toyota Camry"
                assert await catalog.get_model_label(404) is None

                await users.clear_vehicle(1)  # пользователя ещё нет: ничего не происходит
                await users.save_vehicle(1, 5, 2018, None)
                saved = await users.get_vehicle(1)
                assert saved is not None and saved.label == "Toyota Camry, 2018"

                await users.clear_vehicle(1)
                assert await users.get_vehicle(1) is None
                await users.save_vehicle(1, 5, 2020, None)  # после очистки выбрать заново можно
                assert (await users.get_vehicle(1)) is not None
        finally:
            await engine.dispose()

    asyncio.run(scenario())
