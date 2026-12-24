from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Option:
    """Элемент списка для выбора: марка, модель, двигатель, категория."""

    id: int
    name: str


@dataclass(frozen=True)
class Category:
    id: int
    name: str
    parent_id: int | None  # None у корневой категории


@dataclass(frozen=True)
class Product:
    id: int
    article: str
    name: str
    manufacturer: str
    price: Decimal | None  # None: действующая цена не задана
    category_id: int | None
    price_is_from: bool = False  # True: price это минимальная цена среди вариантов товара


@dataclass(frozen=True)
class StoreStock:
    store_name: str
    address: str
    city: str
    quantity: int


@dataclass(frozen=True)
class Vehicle:
    """Автомобиль, выбранный пользователем. Двигатель в MVP на совместимость не влияет."""

    model_id: int
    year: int


@dataclass(frozen=True)
class SavedVehicle:
    """Автомобиль, сохранённый у пользователя."""

    model_id: int
    year: int
    engine_id: int | None
    label: str  # например, «Toyota Camry, 2018»


@dataclass(frozen=True)
class StoreContact:
    name: str
    address: str
    city: str
    phone: str
