"""Проверки самих тестовых данных, без базы: ссылки между таблицами и крайние случаи на месте."""

from collections import Counter

from autodetail_bots.domain.pagination import PAGE_SIZE, page_count
from autodetail_bots.infrastructure.db.seed_data import CATEGORIES, PRODUCTS, STORES, VEHICLES, Tree, _generated


def names(tree: Tree) -> list[str]:
    """Все категории дерева: и разделы, и листья."""
    if isinstance(tree, list):
        return tree
    return [n for name, sub in tree.items() for n in [name, *names(sub)]]


def leaves(tree: Tree) -> list[str]:
    if isinstance(tree, list):
        return tree
    return [leaf for sub in tree.values() for leaf in leaves(sub)]


def visible_per_category() -> Counter[str]:
    return Counter(p.category for p in PRODUCTS if p.is_active)


def test_articles_are_unique():
    articles = [p.article for p in PRODUCTS]
    assert len(articles) == len(set(articles))


def test_category_names_are_unique():
    all_names = names(CATEGORIES)
    assert len(all_names) == len(set(all_names))


def test_products_point_to_existing_categories_and_cars():
    categories = set(leaves(CATEGORIES))
    models = {(make, model) for make, items in VEHICLES.items() for model in items}
    for product in PRODUCTS:
        assert product.category in categories, product.article
        for make, model, year_from, year_to in product.fitments:
            assert (make, model) in models, product.article
            assert year_to is None or year_from <= year_to, product.article


def test_enough_data_for_pagination():
    counts = visible_per_category()
    assert page_count(counts["Масляные фильтры"]) == 3
    assert counts["Свечи накаливания"] == PAGE_SIZE  # ровно одна страница
    assert counts["Антифриз"] == PAGE_SIZE + 1  # на второй странице один товар
    assert counts["Пружины"] == 0  # пустая категория: скрытый товар не считается


def test_podveska_is_a_three_level_branch():
    assert isinstance(CATEGORIES["Подвеска"], dict)
    assert leaves(CATEGORIES["Подвеска"]) == [
        "Амортизаторы",
        "Пружины",
        "Шаровые опоры",
        "Сайлентблоки",
        "Стойки стабилизатора",
        "Ступичные подшипники",
    ]


def test_edge_cases_are_present():
    assert any(p.price is None and not p.variants for p in PRODUCTS)
    assert any(p.variants for p in PRODUCTS)
    assert any(not p.is_active for p in PRODUCTS)
    assert any(p.stock == "edge" for p in PRODUCTS)
    assert any(p.stock == "none" for p in PRODUCTS)
    assert any(not p.fitments for p in PRODUCTS)  # статус «Неизвестно»
    assert any(store.get("is_active") is False for store in STORES)
    assert any(store["address"] is None for store in STORES)
    assert any(not engines for models in VEHICLES.values() for engines in models.values())


def test_generated_data_is_stable():
    assert _generated() == _generated()
