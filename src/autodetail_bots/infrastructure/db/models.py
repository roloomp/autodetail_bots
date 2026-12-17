from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
    true,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


# значения по умолчанию для записей, созданных самим ботом
MANUAL_SOURCE = "manual"
RETAIL_PRICE = "retail"
CURRENCY_RUB = "RUB"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    # последний выбранный автомобиль
    model_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_models.id"))
    year: Mapped[int | None]
    engine_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_engines.id"))


class VehicleMake(Base):
    __tablename__ = "vehicle_makes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class VehicleModel(Base):
    __tablename__ = "vehicle_models"
    __table_args__ = (UniqueConstraint("make_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    make_id: Mapped[int] = mapped_column(ForeignKey("vehicle_makes.id"))
    name: Mapped[str] = mapped_column(String(100))


class VehicleEngine(Base):
    __tablename__ = "vehicle_engines"

    id: Mapped[int] = mapped_column(primary_key=True)
    model_id: Mapped[int] = mapped_column(ForeignKey("vehicle_models.id"))
    name: Mapped[str] = mapped_column(String(100))
    engine_code: Mapped[str | None] = mapped_column(String(50))
    fuel_type: Mapped[str | None] = mapped_column(String(30))
    displacement: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))


class ProductCategory(Base):
    __tablename__ = "product_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("product_categories.id"))


class Product(Base):
    __tablename__ = "products"
    # у записей без external_id значение NULL, поэтому они друг другу не мешают
    __table_args__ = (UniqueConstraint("source_system", "external_id", name="uq_products_source_external"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    article: Mapped[str | None] = mapped_column(String(255), index=True)
    name: Mapped[str] = mapped_column(String(1024))
    manufacturer: Mapped[str | None] = mapped_column(String(255))
    category_id: Mapped[int | None] = mapped_column(ForeignKey("product_categories.id"))
    full_name: Mapped[str | None] = mapped_column(Text)
    brand: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(server_default=true())  # False: товар не показывается
    source_system: Mapped[str] = mapped_column(String(32), server_default=MANUAL_SOURCE)
    external_id: Mapped[str | None] = mapped_column(String(100))


class ProductCharacteristic(Base):
    """Вариант товара (сторона, размер и т. п.), по которому могут различаться цена и остаток."""

    __tablename__ = "product_characteristics"
    __table_args__ = (
        # одна внешняя характеристика может быть общей для нескольких товаров, поэтому product_id входит в ключ
        UniqueConstraint("product_id", "source_system", "external_id", name="uq_product_characteristics_external"),
        # на эту пару ссылаются цены и остатки: характеристика обязана принадлежать тому же товару
        UniqueConstraint("id", "product_id", name="uq_product_characteristics_id_product"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(255))
    source_system: Mapped[str] = mapped_column(String(32), server_default=MANUAL_SOURCE)
    external_id: Mapped[str | None] = mapped_column(String(100))


class ProductPrice(Base):
    """Цена товара, действующая с указанного момента. characteristic_id = NULL означает цену самого товара."""

    __tablename__ = "product_prices"
    __table_args__ = (
        ForeignKeyConstraint(
            ["characteristic_id", "product_id"],
            ["product_characteristics.id", "product_characteristics.product_id"],
            name="fk_product_prices_characteristic",
        ),
        UniqueConstraint(
            "product_id",
            "characteristic_id",
            "price_type",
            "currency",
            "valid_from",
            name="uq_product_prices_version",
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    characteristic_id: Mapped[int | None]
    price_type: Mapped[str] = mapped_column(String(32), server_default=RETAIL_PRICE)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    currency: Mapped[str] = mapped_column(String(3), server_default=CURRENCY_RUB)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProductImage(Base):
    """Сведения об изображении. Сам файл лежит вне этой таблицы: локально или по внешней ссылке."""

    __tablename__ = "product_images"
    __table_args__ = (
        # не больше одного основного изображения у товара
        Index("uq_product_images_primary", "product_id", unique=True, postgresql_where=text("is_primary")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    file_name: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    storage_type: Mapped[str] = mapped_column(String(16))  # "local" или "external"
    storage_ref: Mapped[str] = mapped_column(String(1024))  # путь, URL или ключ в хранилище
    is_primary: Mapped[bool] = mapped_column(server_default=false())


class ProductFitment(Base):
    __tablename__ = "product_fitments"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    model_id: Mapped[int] = mapped_column(ForeignKey("vehicle_models.id"))
    year_from: Mapped[int | None]
    year_to: Mapped[int | None]


class Store(Base):
    __tablename__ = "stores"
    __table_args__ = (UniqueConstraint("source_system", "external_id", name="uq_stores_source_external"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(String(1024))
    city: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(server_default=true())  # False: брак, транзит и т. п.
    source_system: Mapped[str] = mapped_column(String(32), server_default=MANUAL_SOURCE)
    external_id: Mapped[str | None] = mapped_column(String(100))


class Inventory(Base):
    __tablename__ = "inventory"
    __table_args__ = (
        ForeignKeyConstraint(
            ["characteristic_id", "product_id"],
            ["product_characteristics.id", "product_characteristics.product_id"],
            name="fk_inventory_characteristic",
        ),
        UniqueConstraint(
            "product_id",
            "store_id",
            "characteristic_id",
            name="uq_inventory_product_store_characteristic",
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    characteristic_id: Mapped[int | None]
    # остатки из учётной системы хранятся как есть: бывают дробные и отрицательные
    quantity: Mapped[Decimal] = mapped_column(Numeric(15, 3), default=0)  # фактический остаток
    available_quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(15, 3)
    )  # NULL: отдельно не учитывается, доступно всё фактическое
