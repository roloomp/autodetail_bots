"""Тестовые данные для бота: автомобили, категории, магазины и товары.

Данные придуманы и не относятся к реальному магазину. Часть товаров заведена нарочно «неудобной»,
чтобы на них можно было проверить крайние случаи: см. SPECIAL ниже.
"""

import random
from dataclasses import dataclass
from typing import Literal

# марка -> модель -> двигатели (код, топливо, объём)
VEHICLES: dict[str, dict[str, list[tuple[str, str, str]]]] = {
    "Toyota": {
        "Land Cruiser Prado": [("1GR-FE", "бензин", "4.0"), ("1KD-FTV", "дизель", "3.0")],
        "Land Cruiser 200": [("1UR-FE", "бензин", "4.6"), ("1VD-FTV", "дизель", "4.5")],
        "RAV4": [("2AZ-FE", "бензин", "2.4"), ("3ZR-FE", "бензин", "2.0")],
        "Camry": [("2AR-FE", "бензин", "2.5"), ("2GR-FE", "бензин", "3.5")],
        "Corolla": [("1NZ-FE", "бензин", "1.5"), ("1ZR-FE", "бензин", "1.6")],
        "Hilux": [("1GD-FTV", "дизель", "2.8")],
        "Highlander": [("2GR-FE", "бензин", "3.5")],
    },
    "Mitsubishi": {
        "L200": [("4D56", "дизель", "2.5")],
        "Pajero": [("6G72", "бензин", "3.0")],
        "Pajero Sport": [("4D56", "дизель", "2.5"), ("6B31", "бензин", "3.0")],
        "Outlander": [("4B12", "бензин", "2.4"), ("4B11", "бензин", "2.0")],
        "ASX": [("4B11", "бензин", "2.0")],
    },
    "Nissan": {
        "X-Trail": [("QR25DE", "бензин", "2.5"), ("MR20DE", "бензин", "2.0")],
        "Patrol": [("TB48DE", "бензин", "4.8")],
        "Qashqai": [("MR20DE", "бензин", "2.0")],
        "Navara": [("YD25DDTi", "дизель", "2.5")],
        "Almera": [("K4M", "бензин", "1.6")],
    },
    "Subaru": {
        "Forester": [("EJ20", "бензин", "2.0"), ("FB20", "бензин", "2.0")],
        "Outback": [("FB25", "бензин", "2.5")],
        "Impreza": [("EJ15", "бензин", "1.5"), ("FB16", "бензин", "1.6")],
        "XV": [("FB20", "бензин", "2.0")],
    },
    "Honda": {
        "CR-V": [("K24A", "бензин", "2.4"), ("R20A", "бензин", "2.0")],
        "Civic": [("R18A", "бензин", "1.8")],
        "Accord": [("K24Z3", "бензин", "2.4")],
    },
    "Mazda": {
        "Mazda3": [("PE-VPS", "бензин", "2.0")],
        "Mazda6": [("PY-VPS", "бензин", "2.5")],
        "CX-5": [("PE-VPS", "бензин", "2.0"), ("PY-VPS", "бензин", "2.5")],
    },
    "Suzuki": {
        "Grand Vitara": [("J24B", "бензин", "2.4")],
        "Jimny": [("M13A", "бензин", "1.3")],
    },
    "Isuzu": {"D-Max": [("4JJ1", "дизель", "3.0")]},
    "УАЗ": {
        "Patriot": [("ZMZ-409", "бензин", "2.7")],
        "Буханка": [("ZMZ-409", "бензин", "2.7")],
        "Хантер": [("ZMZ-409", "бензин", "2.7")],
    },
    "ГАЗ": {
        "Газель Next": [("A274", "бензин", "2.7"), ("A275", "дизель", "2.8")],
        "Соболь": [],  # у модели нет двигателей: на этом шаге остаётся только «Не знаю / пропустить»
    },
    "Lada": {
        "Niva Legend": [("21214", "бензин", "1.7")],
        "Niva Travel": [("21179", "бензин", "1.7")],
        "Granta": [("11186", "бензин", "1.6")],
        "Vesta": [("21129", "бензин", "1.6")],
        "Largus": [("K7M", "бензин", "1.6")],
    },
    "Hyundai": {
        "Solaris": [("G4FC", "бензин", "1.6")],
        "Creta": [("G4FG", "бензин", "1.6")],
        "Tucson": [("G4NA", "бензин", "2.0")],
        "Santa Fe": [("D4HB", "дизель", "2.2")],
        "Elantra": [("G4NB", "бензин", "1.8")],
    },
    "Kia": {
        "Rio": [("G4FC", "бензин", "1.6")],
        "Sportage": [("G4NA", "бензин", "2.0")],
        "Ceed": [("G4FG", "бензин", "1.6")],
        "Sorento": [("D4HB", "дизель", "2.2")],
    },
    "Volkswagen": {
        "Polo": [("CFNA", "бензин", "1.6")],
        "Tiguan": [("CAWB", "бензин", "2.0")],
        "Passat": [("CDAB", "бензин", "1.8")],
    },
    "Skoda": {
        "Octavia": [("CWVA", "бензин", "1.6")],
        "Rapid": [("CFNA", "бензин", "1.6")],
        "Kodiaq": [("DKZA", "бензин", "2.0")],
    },
    "Renault": {
        "Duster": [("K4M", "бензин", "1.6"), ("F4R", "бензин", "2.0")],
        "Logan": [("K7M", "бензин", "1.6")],
        "Sandero": [("K7M", "бензин", "1.6")],
    },
    "Ford": {
        "Focus": [("Duratec", "бензин", "1.6")],
        "Kuga": [("MGDA", "бензин", "2.5")],
        "Mondeo": [("Duratec", "бензин", "2.0")],
    },
    "Chevrolet": {
        "Niva": [("2123", "бензин", "1.7")],
        "Cruze": [("F16D4", "бензин", "1.6")],
    },
    "BMW": {
        "3 Series": [("N46B20", "бензин", "2.0")],
        "X5": [("N55B30", "бензин", "3.0")],
    },
    "Mercedes-Benz": {
        "C-Class": [("M271", "бензин", "1.8")],
        "E-Class": [("M272", "бензин", "3.5")],
    },
}

# Категории: имя -> подкатегории. Подкатегории могут быть вложенными, товары лежат в листьях.
# «Подвеска» нарочно трёхуровневая; «Пружины» нарочно без видимых товаров.
Tree = dict[str, "Tree"] | list[str]
CATEGORIES: dict[str, Tree] = {
    "Двигатель": [
        "Масляные фильтры",
        "Воздушные фильтры",
        "Топливные фильтры",
        "Свечи зажигания",
        "Свечи накаливания",
        "Ремни и ролики ГРМ",
    ],
    "Тормозная система": ["Тормозные колодки", "Тормозные диски"],
    "Подвеска": {
        "Амортизаторы и пружины": ["Амортизаторы", "Пружины"],
        "Рычаги и опоры": ["Шаровые опоры", "Сайлентблоки", "Стойки стабилизатора"],
        "Ступицы": ["Ступичные подшипники"],
    },
    "Трансмиссия": ["Комплекты сцепления", "ШРУС"],
    "Электрика": ["Аккумуляторы", "Генераторы", "Лампы"],
    "Масла и жидкости": ["Моторные масла", "Антифриз", "Тормозная жидкость", "Трансмиссионные масла"],
    "Охлаждение": ["Радиаторы", "Термостаты"],
    "Салон и кузов": ["Салонные фильтры", "Щётки стеклоочистителя", "Зеркала"],
}

STORES: list[dict[str, str | bool | None]] = [
    {"name": "Автодеталь — Центр", "address": "ул. Тестовая, 1", "city": "Якутск", "phone": "+7 (4112) 00-00-01"},
    {"name": "Автодеталь — Автовокзал", "address": "ул. Тестовая, 2", "city": "Якутск", "phone": "+7 (4112) 00-00-02"},
    {"name": "Автодеталь — 202 мкр", "address": "ул. Тестовая, 3", "city": "Якутск", "phone": "+7 (4112) 00-00-03"},
    {
        "name": "Автодеталь — Маганский тракт",
        "address": "Маганский тракт, 4 км, 12",
        "city": "Якутск",
        "phone": "+7 (4112) 00-00-04",
    },
    {"name": "Автодеталь — Нерюнгри", "address": "пр. Тестовый, 8", "city": "Нерюнгри", "phone": "+7 (41147) 0-00-02"},
    # адрес не заполнен: в карточке не должно быть пустых запятых
    {"name": "Автодеталь — Пункт выдачи", "address": None, "city": None, "phone": None},
    # служебный склад: покупателям не показывается, хотя остатки на нём есть
    {"name": "Склад брака", "address": None, "city": None, "phone": None, "is_active": False},
]

# --- товары

FitmentRow = tuple[str, str, int, int | None]  # марка, модель, год от, год до
Stock = Literal["random", "none", "all", "edge"]


@dataclass(frozen=True)
class Variant:
    """Вариант товара со своей ценой: у такого товара цены нет, бот пишет «от N ₽»."""

    name: str
    price: str


@dataclass(frozen=True)
class ProductSpec:
    article: str
    name: str
    manufacturer: str
    price: str | None  # None: цена не задана, бот пишет «уточняйте»
    category: str
    fitments: tuple[FitmentRow, ...] = ()  # пусто: данных нет, статус «Неизвестно»
    is_active: bool = True
    stock: Stock = "random"  # none: нигде нет; all: везде есть; edge: отрицательный остаток и резерв
    variants: tuple[Variant, ...] = ()


# Исходные товары. Артикулы нужны документации и примерам, поэтому их не меняем.
BASE_ROWS: list[tuple[str, str, str, str, str, list[FitmentRow]]] = [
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

FILTER_BRANDS = ["MANN-FILTER", "Bosch", "Mahle", "Filtron", "Sakura", "Fram", "Hengst", "Knecht", "Champion"]
PART_BRANDS = ["Febest", "Lemforder", "Sasic", "TRW", "Monroe", "Gates", "SKF", "Febi", "Ruville", "Lynx"]
OIL_BRANDS = ["Mobil", "Shell", "Castrol", "Lukoil", "Total", "Liqui Moly", "ZIC", "Idemitsu"]


@dataclass(frozen=True)
class Line:
    """Строка для генерации: из неё получается по одному товару на каждый бренд из пула."""

    prefix: str
    name: str
    base_price: int
    category: str
    brands: list[str]
    count: int  # сколько брендов из пула взять
    universal: bool = False  # True: совместимость не заводится, статус «Неизвестно»


LINES = [
    Line(
        "OF",
        "Масляный фильтр",
        600,
        "Масляные фильтры",
        FILTER_BRANDS + ["Denso", "Nissan", "Toyota", "Hyundai", "Mitsubishi"],
        14,
    ),
    Line("AI", "Воздушный фильтр", 750, "Воздушные фильтры", FILTER_BRANDS, 9),
    Line("FF", "Топливный фильтр", 900, "Топливные фильтры", FILTER_BRANDS, 6),
    Line("SP", "Свечи зажигания (комплект 4 шт.)", 1700, "Свечи зажигания", ["NGK", "Denso", "Bosch", "Champion"], 4),
    Line("GP", "Свечи накаливания (комплект 4 шт.)", 4500, "Свечи накаливания", PART_BRANDS, 7),
    Line("TB", "Ремень ГРМ", 2300, "Ремни и ролики ГРМ", ["Gates", "Contitech", "Dayco", "SKF", "Bosch"], 5),
    Line("BP", "Тормозные колодки передние", 2800, "Тормозные колодки", PART_BRANDS, 6),
    Line("BR", "Тормозные колодки задние", 2400, "Тормозные колодки", PART_BRANDS, 6),
    Line("BD", "Тормозной диск передний", 3900, "Тормозные диски", PART_BRANDS, 5),
    Line("SH", "Амортизатор передний", 5800, "Амортизаторы", ["KYB", "Sachs", "Monroe", "Bilstein", "Febest"], 5),
    Line("BJ", "Шаровая опора", 1300, "Шаровые опоры", PART_BRANDS, 5),
    Line("SB", "Сайлентблок рычага", 700, "Сайлентблоки", PART_BRANDS, 4),
    Line("ST", "Стойка стабилизатора", 900, "Стойки стабилизатора", PART_BRANDS, 4),
    Line("WB", "Ступичный подшипник", 2800, "Ступичные подшипники", ["SKF", "FAG", "NSK", "Febest"], 4),
    Line("CL", "Комплект сцепления", 9500, "Комплекты сцепления", ["Sachs", "Valeo", "LUK", "Exedy"], 4),
    Line("CV", "ШРУС наружный", 3900, "ШРУС", ["GKN", "Febest", "Lobro", "SKF"], 4),
    Line("BT", "Аккумулятор 60 Ah", 9000, "Аккумуляторы", ["Bosch", "Tyumen", "Topla", "Mutlu"], 4, universal=True),
    Line("AL", "Генератор", 14000, "Генераторы", ["Bosch", "Valeo", "Denso"], 3),
    Line("LB", "Лампа H7, 12 В", 450, "Лампы", ["Osram", "Philips", "Narva", "Bosch"], 4, universal=True),
    Line("OL", "Моторное масло 5W-30, 4 л", 4000, "Моторные масла", OIL_BRANDS, 8, universal=True),
    Line(
        "AF",
        "Антифриз G12, 5 л",
        1000,
        "Антифриз",
        ["Sintec", "Felix", "Lukoil", "Castrol", "Mobil", "Total", "Shell", "ZIC"],
        8,
        universal=True,
    ),
    Line(
        "BF",
        "Тормозная жидкость DOT 4, 1 л",
        450,
        "Тормозная жидкость",
        ["ATE", "Bosch", "Lukoil", "Castrol"],
        4,
        universal=True,
    ),
    Line("TO", "Трансмиссионное масло 75W-90, 1 л", 1500, "Трансмиссионные масла", OIL_BRANDS, 4, universal=True),
    Line("RD", "Радиатор охлаждения", 8500, "Радиаторы", ["Nissens", "Luzar", "Valeo", "Sat"], 4),
    Line("TH", "Термостат", 1400, "Термостаты", ["Gates", "Wahler", "Luzar"], 3),
    Line("CF", "Салонный фильтр", 550, "Салонные фильтры", FILTER_BRANDS, 6),
    Line(
        "WP",
        "Щётки стеклоочистителя (комплект)",
        1600,
        "Щётки стеклоочистителя",
        ["Bosch", "Denso", "Valeo", "Champion"],
        4,
        universal=True,
    ),
    Line("MR", "Зеркало боковое", 3200, "Зеркала", ["Tyg", "Depo", "Sat"], 3),
]

# Особые товары для проверки крайних случаев
SPECIAL = [
    # цены нет
    ProductSpec(
        "NP-9001",
        "Комплект ГРМ (цена по запросу)",
        "Gates",
        None,
        "Ремни и ролики ГРМ",
        (("Toyota", "Land Cruiser Prado", 2003, 2009),),
    ),
    # очень длинное название: проверяем сокращение в кнопках и карточке
    ProductSpec(
        "LN-9002",
        "Комплект тормозных колодок передних усиленных для тяжёлых условий эксплуатации "
        "(северное исполнение, до −50 °C)",
        "Sangsin Brake",
        "6900",
        "Тормозные колодки",
        (("УАЗ", "Patriot", 2005, None),),
    ),
    # отрицательный остаток в одном магазине, резерв в другом
    ProductSpec("BF-9003", "Тормозная жидкость DOT 5.1, 1 л", "Liqui Moly", "790", "Тормозная жидкость", stock="edge"),
    # нигде нет в наличии
    ProductSpec(
        "OL-9004",
        "Моторное масло 0W-20, 4 л (под заказ)",
        "Toyota",
        "5200",
        "Моторные масла",
        (("Toyota", "Camry", 2012, None),),
        stock="none",
    ),
    # скрытый товар: бот его не показывает
    ProductSpec("HID-9005", "Пружина подвески (снята с продажи)", "Lesjofors", "3100", "Пружины", is_active=False),
    # есть во всех магазинах
    ProductSpec(
        "OL-9006",
        "Масло для УАЗ 10W-40, 5 л",
        "Lukoil",
        "2300",
        "Моторные масла",
        (("УАЗ", "Patriot", 2005, None), ("УАЗ", "Хантер", 2003, None)),
        stock="all",
    ),
    # HTML-символы в названии: проверяем экранирование
    ProductSpec("LB-9007", "Лампа H4 «Premium» <12 В> & Co", "Narva", "520", "Лампы", stock="all"),
    # цены только у вариантов: бот покажет «от N ₽»
    ProductSpec(
        "SH-5101",
        "Амортизатор передний (левый/правый)",
        "KYB",
        None,
        "Амортизаторы",
        (("Toyota", "Camry", 2011, 2017),),
        variants=(Variant("левый", "6100"), Variant("правый", "6300")),
    ),
]


def _fitments(rng: random.Random, universal: bool) -> tuple[FitmentRow, ...]:
    if universal:
        return ()
    models = [(make, model) for make, items in VEHICLES.items() for model in items]
    rows = []
    for make, model in rng.sample(models, rng.randint(1, 3)):
        year_from = rng.randint(2000, 2016)
        year_to = None if rng.random() < 0.3 else min(year_from + rng.randint(5, 12), 2025)
        rows.append((make, model, year_from, year_to))
    return tuple(rows)


def _generated() -> list[ProductSpec]:
    """Товары по шаблонам. Генератор с фиксированным зерном даёт одни и те же данные при каждом запуске."""
    rng = random.Random(7)
    numbers: dict[str, int] = {}
    products = []
    for line in LINES:
        for brand in line.brands[: line.count]:
            number = numbers.get(line.prefix, 1100)
            numbers[line.prefix] = number + 1
            price = round(line.base_price * rng.uniform(0.7, 1.6) / 10) * 10
            amount = f"{price - 0.10:.2f}" if price < 1000 and rng.random() < 0.3 else str(price)
            products.append(
                ProductSpec(
                    f"{line.prefix}-{number}", line.name, brand, amount, line.category, _fitments(rng, line.universal)
                )
            )
    return products


PRODUCTS: list[ProductSpec] = [
    *(ProductSpec(*row[:5], tuple(row[5])) for row in BASE_ROWS),
    *_generated(),
    *SPECIAL,
]
